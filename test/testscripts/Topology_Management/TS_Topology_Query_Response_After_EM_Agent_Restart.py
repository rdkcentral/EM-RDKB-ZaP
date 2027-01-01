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
from rdkbmeshzap.common_utils import device_utils, report_logger
from rdkbmeshzap.common_utils.topology_utils import *

def test_topology_query_response_after_em_agent_restart(initialize):
    """
    Restart em_agent on all Extenders and validate Controller
    Topology Query/Response exchanges after service recovery.
    """
    report_logger.print_test("Entering test_topology_query_response_after_em_agent_restart")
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

        # Retrieve the configured agent service before restarting it.
        report_logger.print_step("STEP 2: Identify the configured Extender service to restart")
        em_agent_service = get_em_services(initialize, "extender", service="em_agent")
        if not em_agent_service:
            report_logger.print_error("FAIL: The Extender service is not configured")
            return
        report_logger.print_info(f"INFO: Extender service to restart: {em_agent_service}")
        core_dump_baselines = {extender: initialize.get_time_stamp(extender) for extender in extenders}

        # Restart the agent service concurrently on every enabled Extender.
        report_logger.print_step(f"STEP 3: Restart {em_agent_service} on all Extenders")
        restart_failures = {}
        with ThreadPoolExecutor(max_workers=len(extenders)) as executor:
            futures = {
                executor.submit(initialize.restart_service, extender, em_agent_service): extender
                for extender in extenders
            }
            for future in as_completed(futures):
                extender = futures[future]
                try:
                    future.result()
                    report_logger.print_success(f"PASS: Restarted {em_agent_service} on {extender}")
                except Exception as error:
                    restart_failures[extender] = error
                    report_logger.print_error(f"FAIL: Could not restart {em_agent_service} on {extender}: {error}")
        if restart_failures:
            return

        # Start the Controller capture after all Extender service restarts succeed.
        capture_name = device_utils.start_capture(initialize, "controller", "topology_query_response_after_em_agent_restart", step=4)
        capture_started = True

        # Confirm em_agent is active on every Extender within the recovery timeout.
        report_logger.print_step(f"STEP 5: Verify {em_agent_service} service recovery on all Extenders")
        service_failures = []
        with ThreadPoolExecutor(max_workers=len(extenders)) as executor:
            futures = {
                executor.submit(
                    device_utils.verify_services,
                    initialize,
                    extender,
                    (em_agent_service,),
                    time.monotonic() + SERVICE_RECOVERY_TIMEOUT,
                ): extender
                for extender in extenders
            }
            for future in as_completed(futures):
                extender = futures[future]
                try:
                    active = future.result()
                except Exception as error:
                    active = False
                    report_logger.print_error(f"FAIL: Could not verify {em_agent_service} on {extender}: {error}")
                if active:
                    report_logger.print_success(f"PASS: {em_agent_service} recovered on {extender}")
                else:
                    service_failures.append(extender)
                    report_logger.print_error(f"FAIL: {em_agent_service} is not active on {extender}")
        if service_failures:
            return

        # Allow recovered Extenders to exchange and propagate topology information.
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

        # Check for core dumps after the restarted services have completed recovery.
        report_logger.print_step(f"STEP 8: Check all Extenders for core dumps after {em_agent_service} restart")
        core_dump_failures = False
        for extender in extenders:
            core_dump_files = initialize.get_core_dump_status(extender, core_dump_baselines[extender])
            if core_dump_files:
                core_dump_failures = True
                report_logger.print_error(f"FAIL: Core dump(s) found on {extender}: {', '.join(core_dump_files)}")
            else:
                report_logger.print_success(f"PASS: No new core dumps found on {extender}")
        if core_dump_failures:
            return

        # Extract Query/Response packets from the captured traffic.
        report_logger.print_step("STEP 9: Extract Topology Query/Response details from the IEEE 1905 capture")
        details = extract_topology_query_response_details(pcap_file)
        if not details:
            report_logger.print_error("FAIL: No Topology Query/Response messages were found in the captured IEEE 1905 traffic")
            return
        report_logger.print_success(f"PASS: Extracted details for {len(details)} Topology Query/Response message(s) from the IEEE 1905 capture data")

        # Validate captured exchanges for every configured Controller–Extender pair.
        report_logger.print_step("STEP 10: Validate Topology Query/Response exchanges in the captured traffic")
        if not validate_topology_query_response_exchanges( details, expected_devices["controller"], [expected_devices[extender] for extender in extenders], step=10, ):
            report_logger.print_error("FAIL: One or more Controller/Extender Query/Response exchanges did not meet validation requirements")
            return
        report_logger.print_success("PASS: Every Controller/Extender Query received a matching Response within 1 second")
    finally:
        if capture_started:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Capture cleanup failed: {error}")
        report_logger.print_test("Exiting test_topology_query_response_after_em_agent_restart")
