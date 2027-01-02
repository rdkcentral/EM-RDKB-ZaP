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

POST_RECOVERY_CAPTURE_SECONDS = 60


def test_topology_query_response_after_extender_reboots(initialize):
    """
    Reboot all Extenders and validate Topology Query/Response exchanges after recovery.
    """
    report_logger.print_test("Entering test_topology_query_response_after_extender_reboots")
    capture_name = None
    capture_started = False
    try:
        # Identify enabled Extenders and collect device AL MAC addresses for validation.
        report_logger.print_step("STEP 1: Identify enabled Extenders and collect device AL MAC addresses")
        extenders = device_utils.get_enabled_extenders(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders found in infra.yaml")
            return
        expected_devices = device_utils.get_enabled_device_al_macs(initialize)
        report_logger.print_info(f"INFO: Found {len(extenders)} enabled Extenders: {extenders}")
        if "controller" not in expected_devices:
            report_logger.print_error("FAIL: Could not collect the Controller AL MAC address")
            return
        missing = [device for device in extenders if device not in expected_devices]
        if missing:
            report_logger.print_error("FAIL: Could not collect AL MAC addresses for: " + ", ".join(missing))
            return
        report_logger.print_success("PASS: Collected AL MAC addresses for all devices")

        # Reboot all enabled Extenders concurrently before observing recovery traffic.
        report_logger.print_step("STEP 2: Reboot all enabled Extenders concurrently")
        pre_reboot_boot_ids = {
            extender: initialize.get_device_boot_id(extender, method="cli")
            for extender in extenders
        }
        reboot_started_at = time.monotonic()
        reboot_errors = {}
        with ThreadPoolExecutor(max_workers=len(extenders)) as executor:
            futures = {
                executor.submit(initialize.reboot_device, extender, method="cli"): extender
                for extender in extenders
            }
            for future in as_completed(futures):
                extender = futures[future]
                try:
                    future.result()
                    report_logger.print_info(f"INFO: Reboot command completed for {extender}")
                except Exception as error:
                    reboot_errors[extender] = error
                    report_logger.print_error(f"FAIL: Reboot command failed for {extender}: {error}")
        if reboot_errors:
            return

        # Start the Controller capture after the Extender reboot commands complete.
        capture_name = device_utils.start_capture(initialize, "controller", "topology_query_response_after_extender_reboots", step=3)
        capture_started = True

        # Allow the Extenders to leave their pre-reboot state before recovery validation.
        time.sleep(30)

        # Recover all rebooted Extenders concurrently within the recovery KPI.
        report_logger.print_step("STEP 4: Recover all rebooted Extenders concurrently")
        recovery_results = {}
        with ThreadPoolExecutor(max_workers=len(extenders)) as executor:
            futures = {
                executor.submit(
                    recovery_utils.recover_device,
                    initialize,
                    extender,
                    reboot_started_at,
                    recovery_results,
                    recovery_type="agent",
                    pre_reboot_boot_id=pre_reboot_boot_ids[extender],
                ): extender
                for extender in extenders
                if extender not in reboot_errors
            }
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as error:
                    extender = futures[future]
                    recovery_results[extender] = error
        failed = [
            extender for extender in extenders
            if not isinstance(recovery_results.get(extender), (int, float))
            or isinstance(recovery_results.get(extender), bool)
        ]
        if failed:
            report_logger.print_error("FAIL: Extender recovery failed for: " + ", ".join(failed))
            return

        # Continue capturing IEEE 1905 traffic after all Extenders have recovered.
        report_logger.print_step(f"STEP 5: Continue capturing IEEE 1905 traffic for {POST_RECOVERY_CAPTURE_SECONDS}s after Extender recovery")
        time.sleep(POST_RECOVERY_CAPTURE_SECONDS)
        report_logger.print_info("INFO: Completed the IEEE 1905 capture period")

        # Stop the capture and retrieve the PCAP for offline validation.
        report_logger.print_step("STEP 6: Stop and collect the IEEE 1905 capture from the Controller")
        pcap_file = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_started = False
        if not pcap_file or not os.path.isfile(pcap_file):
            report_logger.print_error(f"FAIL: Controller IEEE 1905 capture PCAP was not downloaded: {pcap_file!r}")
            return
        report_logger.print_success(f"PASS: Controller IEEE 1905 capture collected: {pcap_file}")

        # Extract Query/Response and Discovery details from the captured IEEE 1905 traffic.
        report_logger.print_step("STEP 7: Extract Topology Query/Response details from the IEEE 1905 capture")
        details = extract_topology_query_response_details(pcap_file)
        discovery_details = extract_topology_discovery_packet_details(pcap_file)
        if not details:
            report_logger.print_error("FAIL: No Topology Query/Response messages were found in the captured IEEE 1905 traffic")
            return
        report_logger.print_success(f"PASS: Extracted details for {len(details)} Topology Query/Response message(s) from the IEEE 1905 capture data")

        # Validate captured exchanges for every configured Controller–Extender pair.
        report_logger.print_step("STEP 8: Validate Topology Query/Response exchanges in the captured traffic")
        if not validate_topology_query_response_exchanges( details, expected_devices["controller"], [expected_devices[extender] for extender in extenders], step=8, discovery_details=discovery_details, ):
            report_logger.print_error("FAIL: One or more Controller/Extender Query/Response exchanges did not meet validation requirements")
            return
        report_logger.print_success("PASS: Every Controller/Extender Query received a matching Response within 1 second")
    finally:
        if capture_started:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Capture cleanup failed: {error}")
        report_logger.print_test("Exiting test_topology_query_response_after_extender_reboots")
