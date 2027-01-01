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

from packet_analyzer.ieee1905_utils import (
    MSG_TYPE_AP_TOPOLOGY_QUERY,
    MSG_TYPE_AP_TOPOLOGY_RESPONSE,
)
from rdkbmeshzap.common_utils import device_utils, report_logger
from rdkbmeshzap.common_utils.topology_utils import *

def test_topology_query_response_tlv_validation(initialize):
    """Validate captured Query/Response TLVs and message termination."""
    report_logger.print_test("Entering test_topology_query_response_tlv_validation")
    capture_name = None
    capture_started = False
    try:
        # Identify enabled Extenders and collect device AL MAC addresses for validation.
        report_logger.print_step("STEP 1: Identify enabled Extenders and collect device AL MAC addresses")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_info(f"INFO: Found {len(extenders)} enabled Extenders: {extenders}")
        devices = device_utils.get_enabled_device_al_macs(initialize)
        if not extenders or "controller" not in devices:
            report_logger.print_error("FAIL: Required topology devices are unavailable")
            return
        missing = [extender for extender in extenders if extender not in devices]
        if missing:
            report_logger.print_error("FAIL: Missing AL MAC addresses for: " + ", ".join(missing))
            return
        report_logger.print_info("INFO: Collected Controller and Extender AL MAC addresses")

        # Retrieve the configured em_agent service before restarting it.
        report_logger.print_step("STEP 2: Identify the configured Extender em_agent service")
        em_agent_service = get_em_services(initialize, "extender", service="em_agent")
        if not em_agent_service:
            report_logger.print_error("FAIL: Extender em_agent service is not configured")
            return
        report_logger.print_info(f"INFO: Extender service to restart: {em_agent_service}")
        core_dump_baselines = {extender: initialize.get_time_stamp(extender) for extender in extenders}

        # Restart em_agent concurrently on every enabled Extender.
        report_logger.print_step(f"STEP 3: Restart {em_agent_service} on all Extenders")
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
                    report_logger.print_error(f"FAIL: Could not restart {em_agent_service} on {extender}: {error}")
                    return

        # Start the Controller capture after the service restart commands complete.
        capture_name = device_utils.start_capture(initialize, "controller", "topology_query_response_tlv_validation", step=4)
        capture_started = True

        # Confirm em_agent is active on every Extender within the recovery timeout.
        report_logger.print_step(f"STEP 5: Verify {em_agent_service} recovery on all Extenders")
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
            recovery_failed = False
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
                    recovery_failed = True
                    report_logger.print_error(f"FAIL: {em_agent_service} is not active on {extender}")
            if recovery_failed:
                return

        # Allow recovered Extenders to exchange and propagate topology information.
        report_logger.print_step(f"STEP 6: Wait {TOPOLOGY_PROPAGATION_WAIT_SECONDS}s for topology propagation")
        time.sleep(TOPOLOGY_PROPAGATION_WAIT_SECONDS)
        report_logger.print_info("INFO: Topology propagation wait completed")

        # Stop the capture and retrieve the PCAP for offline validation.
        report_logger.print_step("STEP 7: Stop and collect the IEEE 1905 capture from the Controller")
        capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_started = False
        if not capture_path or not os.path.isfile(capture_path):
            report_logger.print_error("FAIL: Topology capture was not downloaded")
            return

        # Check for core dumps created during the Extender service restarts.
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

        # Extract Query/Response details and report their counts separately.
        report_logger.print_step("STEP 9: Extract Topology Query/Response details from the IEEE 1905 capture")
        details = extract_topology_query_response_details(capture_path)
        query_count = sum(
            detail["message_type"] == MSG_TYPE_AP_TOPOLOGY_QUERY for detail in details
        )
        response_count = sum(
            detail["message_type"] == MSG_TYPE_AP_TOPOLOGY_RESPONSE for detail in details
        )
        report_logger.print_success(f"PASS: Extracted {query_count} Topology Query message(s) and {response_count} Topology Response message(s)")
        # Validate each captured Topology Query.
        report_logger.print_step("STEP 10: Validate Topology Query TLVs")
        query_content_valid = validate_topology_query_tlvs(capture_path)
        # Validate each captured Topology Response.
        report_logger.print_step("STEP 11: Validate Topology Response TLVs")
        response_content_valid = validate_topology_response_tlvs(capture_path)
        if not all((query_content_valid, response_content_valid)):
            report_logger.print_error("FAIL: Topology Query/Response TLV validation failed")
            return
        report_logger.print_success("PASS: Every captured Topology Query and Response passed TLV validation")
    finally:
        if capture_started:
            device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        report_logger.print_test("Exiting test_topology_query_response_tlv_validation")
