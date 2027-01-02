# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.

import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from rdkbmeshzap.common_utils import device_utils, recovery_utils, report_logger
from rdkbmeshzap.common_utils.topology_utils import *


def test_topology_query_response_after_controller_reboot(initialize):
    """
    Reboot the Controller and validate Topology Query/Response exchanges after recovery.
    """
    report_logger.print_test("Entering test_topology_query_response_after_controller_reboot")
    capture_name = None
    capture_started = False
    try:
        # Identify enabled Extenders and collect device AL MAC addresses for validation.
        report_logger.print_step("STEP 1: Identify enabled Extenders and collect all device AL MAC addresses")
        extenders = device_utils.get_enabled_extenders(initialize)
        expected_devices = device_utils.get_enabled_device_al_macs(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        report_logger.print_info(f"INFO: Found {len(extenders)} enabled Extenders: {extenders}")
        if "controller" not in expected_devices:
            report_logger.print_error("FAIL: Could not collect the Controller AL MAC address")
            return
        missing = [device for device in extenders if device not in expected_devices]
        if missing:
            report_logger.print_error("FAIL: Could not collect AL MAC addresses for: " + ", ".join(missing))
            return
        report_logger.print_success("PASS: Collected AL MAC addresses for all devices")

        # Reboot the Controller after recording its current boot identifier.
        report_logger.print_step("STEP 2: Reboot the Controller")
        pre_reboot_boot_id = initialize.get_device_boot_id("controller", method="cli")
        reboot_started_at = time.monotonic()
        try:
            initialize.reboot_device("controller", method="cli")
        except Exception as error:
            report_logger.print_error(f"FAIL: Controller reboot command failed: {error}")
            return
        report_logger.print_success("PASS: Controller reboot command executed")
        time.sleep(30)

        # Confirm the Controller returns and its services recover within the KPI.
        report_logger.print_step("STEP 3: Recover the Controller after reboot")
        recovery_results = {}
        try:
            recovery_utils.recover_device(initialize, "controller", reboot_started_at, recovery_results, pre_reboot_boot_id=pre_reboot_boot_id)
        except Exception as error:
            report_logger.print_error(f"FAIL: Controller recovery failed: {error}")
            return
        controller_result = recovery_results.get("controller")
        if isinstance(controller_result, Exception):
            report_logger.print_error(f"FAIL: Controller recovery failed: {controller_result}")
            return
        if controller_result is False or controller_result is None:
            report_logger.print_error("FAIL: Controller recovery result is unavailable")
            return
        report_logger.print_success("PASS: Controller recovered successfully")

        # Start the Controller capture before recovering the Extenders.
        capture_name = device_utils.start_capture(initialize, "controller", "topology_query_response_after_controller_reboot", step=4)
        capture_started = True

        # Recover all Extenders after the Controller becomes available.
        report_logger.print_step("STEP 5: Recover all Extenders after Controller reboot")
        extender_recovery_results = {}
        with ThreadPoolExecutor(max_workers=len(extenders)) as executor:
            futures = {
                executor.submit(
                    recovery_utils.recover_device,
                    initialize,
                    extender,
                    reboot_started_at,
                    extender_recovery_results,
                    recovery_type="controller",
                ): extender
                for extender in extenders
            }
            for future in as_completed(futures):
                extender = futures[future]
                try:
                    future.result()
                except Exception as error:
                    extender_recovery_results[extender] = error

        recovery_failed = False
        for extender in extenders:
            result = extender_recovery_results.get(extender)
            if isinstance(result, BaseException):
                report_logger.print_error(f"FAIL: {extender} recovery failed: {result}")
                recovery_failed = True
            elif result is False or result is None:
                report_logger.print_error(f"FAIL: {extender} recovery result is unavailable")
                recovery_failed = True
            elif not isinstance(result, (int, float)) or isinstance(result, bool):
                report_logger.print_error(f"FAIL: {extender} recovery result is invalid")
                recovery_failed = True
            elif not initialize.is_device_alive(extender):
                report_logger.print_error(f"FAIL: {extender} is not reachable after Controller reboot")
                recovery_failed = True
            else:
                report_logger.print_success(f"PASS: {extender} recovered within the KPI in {result:.1f}s")
        if recovery_failed:
            return

        # Allow recovered devices to exchange and propagate topology information.
        report_logger.print_step(f"STEP 6: Wait {TOPOLOGY_PROPAGATION_WAIT_SECONDS}s for topology propagation")
        time.sleep(TOPOLOGY_PROPAGATION_WAIT_SECONDS)
        report_logger.print_info("INFO: Topology propagation wait completed")

        # Stop the capture and retrieve the PCAP for offline validation.
        report_logger.print_step("STEP 7: Stop and collect the IEEE 1905 capture from the Controller")
        pcap_file = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_started = False
        if not pcap_file or not os.path.isfile(pcap_file):
            report_logger.print_error(f"FAIL: Controller IEEE 1905 capture PCAP was not downloaded: {pcap_file!r}")
            return
        report_logger.print_success(f"PASS: Controller IEEE 1905 capture collected: {pcap_file}")

        # Extract Query/Response details from the captured IEEE 1905 traffic.
        report_logger.print_step("STEP 8: Extract Topology Query/Response details from the IEEE 1905 capture")
        report_logger.print_info("INFO: Extracting Topology Query/Response details")
        details = extract_topology_query_response_details(pcap_file)
        if not details:
            report_logger.print_error("FAIL: No Topology Query/Response messages were found in the captured IEEE 1905 traffic")
            return
        report_logger.print_success(f"PASS: Extracted details for {len(details)} Topology Query/Response message(s) from the IEEE 1905 capture data")

        # Validate captured exchanges for every configured Controller–Extender pair.
        report_logger.print_step("STEP 9: Validate Topology Query/Response exchanges in the captured traffic")
        if not validate_topology_query_response_exchanges(details, expected_devices["controller"], [expected_devices[extender] for extender in extenders], step=9):
            report_logger.print_error("FAIL: Topology Query/Response exchange validation failed")
            return
        report_logger.print_success("PASS: Every captured Topology Query received a matching Topology Response within 1 second")
    finally:
        if capture_started:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Capture cleanup failed: {error}")
        report_logger.print_test("Exiting test_topology_query_response_after_controller_reboot")
