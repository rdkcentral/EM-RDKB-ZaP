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

RESTART_ITERATIONS = 5


def test_topology_query_response_after_em_agent_restart_five_cycles(initialize):
    """
    Restart em_agent on all Extenders for five cycles and validate that every
    captured Query has a timely Response and a unique MID across the capture.
    """
    report_logger.print_test("Entering test_topology_query_response_after_em_agent_restart_five_cycles")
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

        # Retrieve the configured agent service before starting the restart cycles.
        report_logger.print_step("STEP 2: Identify the configured Extender em_agent service")
        em_agent_service = get_em_services(initialize, "extender", service="em_agent")
        if not em_agent_service:
            report_logger.print_error("FAIL: The Extender em_agent service is not configured")
            return
        report_logger.print_info(f"INFO: Extender em_agent service: {em_agent_service}")

        all_iterations_valid = True
        for iteration in range(1, RESTART_ITERATIONS + 1):
            step_number = 3 + (iteration - 1) * 8
            core_dump_baselines = {extender: initialize.get_time_stamp(extender) for extender in extenders}
            # Restart em_agent concurrently on every enabled Extender for this cycle.
            report_logger.print_step(f"STEP {step_number} (Iteration {iteration}): Restart {em_agent_service} on all Extenders")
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
                        report_logger.print_success(f"PASS: Iteration {iteration}: Restarted {em_agent_service} on {extender}")
                    except Exception as error:
                        restart_failures[extender] = error
                        report_logger.print_error(f"FAIL: Iteration {iteration}: Could not restart {em_agent_service} on {extender}: {error}")
            if restart_failures:
                all_iterations_valid = False
                continue

            # Start the Controller capture after the Extender service restarts succeed.
            capture_name = device_utils.start_capture(initialize, "controller", f"topology_query_response_em_agent_restart_cycle_{iteration}", step=step_number + 1)
            capture_started = True

            # Confirm em_agent is active on every Extender within the recovery timeout.
            report_logger.print_step(f"STEP {step_number + 2} (Iteration {iteration}): Verify {em_agent_service} recovery on all Extenders")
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
                        report_logger.print_error(f"FAIL: Iteration {iteration}: Could not verify {em_agent_service} on {extender}: {error}")
                    if active:
                        report_logger.print_success(f"PASS: Iteration {iteration}: {em_agent_service} recovered on {extender}")
                    else:
                        service_failures.append(extender)
                        report_logger.print_error(f"FAIL: Iteration {iteration}: {em_agent_service} is not active on {extender}")
            if service_failures:
                all_iterations_valid = False
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
                capture_started = False
                continue

            # Allow recovered Extenders to exchange and propagate topology information.
            report_logger.print_step(f"STEP {step_number + 3} (Iteration {iteration}): Wait {TOPOLOGY_PROPAGATION_WAIT_SECONDS}s for topology propagation")
            time.sleep(TOPOLOGY_PROPAGATION_WAIT_SECONDS)
            report_logger.print_info(f"INFO: Iteration {iteration}: Topology propagation wait completed")

            # Stop the capture and retrieve the PCAP for offline validation.
            report_logger.print_step(f"STEP {step_number + 4} (Iteration {iteration}): Stop and collect the IEEE 1905 capture from the Controller")
            pcap_file = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            capture_started = False
            if not pcap_file or not os.path.isfile(pcap_file):
                report_logger.print_error(f"FAIL: Iteration {iteration}: Controller IEEE 1905 capture PCAP was not downloaded: {pcap_file!r}")
                all_iterations_valid = False
                continue

            # Check for core dumps created during this Extender service restart cycle.
            report_logger.print_step(f"STEP {step_number + 5} (Iteration {iteration}): Check all Extenders for core dumps after {em_agent_service} restart")
            core_dump_failures = False
            for extender in extenders:
                core_dump_files = initialize.get_core_dump_status(extender, core_dump_baselines[extender])
                if core_dump_files:
                    core_dump_failures = True
                    report_logger.print_error(f"FAIL: Iteration {iteration}: Core dump(s) found on {extender}: {', '.join(core_dump_files)}")
                else:
                    report_logger.print_success(f"PASS: Iteration {iteration}: No new core dumps found on {extender}")
            if core_dump_failures:
                all_iterations_valid = False
                continue

            # Extract Query/Response details from the captured IEEE 1905 traffic.
            report_logger.print_step(f"STEP {step_number + 6} (Iteration {iteration}): Extract Topology Query/Response details from the IEEE 1905 capture")
            details = extract_topology_query_response_details(pcap_file)
            if not details:
                report_logger.print_error(f"FAIL: Iteration {iteration}: No Topology Query/Response messages were found in the captured IEEE 1905 traffic")
                all_iterations_valid = False
                continue
            report_logger.print_success(f"PASS: Iteration {iteration}: Extracted details for {len(details)} Topology Query/Response message(s) from the IEEE 1905 capture data")

            # Validate captured Query/Response exchanges for each configured device pair.
            report_logger.print_step(f"STEP {step_number + 7} (Iteration {iteration}): Validate Topology Query/Response exchanges in the captured traffic")
            if not validate_topology_query_response_exchanges( details, expected_devices["controller"], [expected_devices[extender] for extender in extenders], step=step_number + 7, iteration=iteration, ):
                all_iterations_valid = False
                continue

            report_logger.print_success(f"PASS: Iteration {iteration}: Every captured Topology Query received a matching Topology Response within 1 second")

        if all_iterations_valid:
            report_logger.print_success(f"PASS: All {RESTART_ITERATIONS} restart iterations completed; all captured Queries were answered and Query MIDs were unique")
        else:
            report_logger.print_error(f"FAIL: One or more validation checks failed across the {RESTART_ITERATIONS} restart iterations")
    finally:
        if capture_started:
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Capture cleanup failed: {error}")
        report_logger.print_test("Exiting test_topology_query_response_after_em_agent_restart_five_cycles")
