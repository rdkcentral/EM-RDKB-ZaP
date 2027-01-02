# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.

import os
import random
import time
from rdkbmeshzap.common_utils import device_utils, recovery_utils, report_logger
from rdkbmeshzap.common_utils.topology_utils import *

def test_topology_response_1905_neighbor_device_tlv_validation(initialize):
    """
    Reboot a randomly selected leaf Extender and wait for topology propagation.
    Validate packet presence and known device AL MACs in Neighbor Device TLVs.
    """
    report_logger.print_test("Entering Topology Response 1905 Neighbor Device TLV validation after Extender reboot")
    capture_name = None
    capture_started = False
    try:
        # Collect enabled devices and their AL MAC addresses for later comparison.
        report_logger.print_step("STEP 1: Identify enabled 1905 devices and their AL MAC addresses")
        extenders = device_utils.get_enabled_extenders(initialize)
        expected_devices = device_utils.get_enabled_device_al_macs(initialize)
        if len(extenders) < 2 or "controller" not in expected_devices:
            report_logger.print_error("FAIL: At least two enabled Extenders and a Controller are required")
            return
        missing = [device for device in extenders if device not in expected_devices]
        if missing:
            report_logger.print_error("FAIL: Missing AL MAC addresses for: " + ", ".join(missing))
            return
        report_logger.print_success(f"PASS: Collected AL MAC addresses for the Controller and {len(extenders)} enabled Extender(s)")

        # Select a leaf Extender so no child Extenders are affected by the reboot.
        report_logger.print_step("STEP 2: Select a leaf Extender for reboot")
        devices = ["controller"] + extenders
        parent_by_extender = {}
        for extender in extenders:
            parent, _ = device_utils.get_extender_parent_device(initialize, extender, devices)
            if not parent or parent == extender:
                report_logger.print_error(f"FAIL: Could not identify the parent of {extender}")
                return
            parent_by_extender[extender] = parent
        leaf_extenders = [extender for extender in extenders if extender not in parent_by_extender.values()]
        if not leaf_extenders:
            report_logger.print_error("FAIL: No leaf Extender is available for reboot")
            return
        selected_extender = random.choice(leaf_extenders)
        report_logger.print_info(f"INFO: Selected leaf Extender for reboot: {selected_extender}")

        # Start the Controller capture before rebooting the selected Extender.
        capture_name = device_utils.start_capture(initialize, "controller", "topology_response_1905_neighbor_device_tlv_after_extender_reboot_recovery", step=3)
        capture_started = True

        report_logger.print_step("STEP 4: Reboot and recover the selected leaf Extender")
        pre_reboot_boot_id = initialize.get_device_boot_id(selected_extender, method="cli")
        reboot_started_at_wall = time.time()
        reboot_started_at = time.monotonic()
        initialize.reboot_device(selected_extender, method="cli")
        time.sleep(30)
        recovery_results = {}
        # The recovery API waits for the Extender to become reachable after reboot.
        recovery_utils.recover_device(
            initialize,
            selected_extender,
            reboot_started_at,
            recovery_results,
            recovery_type="agent",
            pre_reboot_boot_id=pre_reboot_boot_id,
        )
        recovery_time = recovery_results.get(selected_extender)
        if not isinstance(recovery_time, (int, float)) or isinstance(recovery_time, bool):
            report_logger.print_error(f"FAIL: {selected_extender} recovery failed")
            return
        # Use reboot start as the post-reboot capture boundary.
        recovery_boundary = reboot_started_at_wall

        # Allow recovered topology information to reach the Controller.
        report_logger.print_step(f"STEP 5: Wait {TOPOLOGY_PROPAGATION_WAIT_SECONDS}s for topology propagation")
        time.sleep(TOPOLOGY_PROPAGATION_WAIT_SECONDS)
        report_logger.print_info("INFO: Topology propagation wait completed")

        # Stop the capture and download it for offline validation.
        report_logger.print_step("STEP 6: Stop and collect the IEEE 1905 capture from the Controller")
        recovery_capture = device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
        capture_started = False
        if not recovery_capture or not os.path.isfile(recovery_capture):
            report_logger.print_error("FAIL: Recovery capture was not collected")
            return
 
        # Count captured Query and Response CMDUs before validating neighbor TLVs.
        report_logger.print_step("STEP 7: Extract Topology Query/Response details from the IEEE 1905 capture")
        recovery_details = extract_topology_query_response_details(recovery_capture)
        discovery_details = extract_topology_discovery_packet_details(recovery_capture)
        rebooted_extender_al_mac = expected_devices[selected_extender].lower()
        topology_discovery_boundary = get_first_topology_discovery_boundary(
            discovery_details, rebooted_extender_al_mac, recovery_boundary
        )
        if topology_discovery_boundary is None:
            report_logger.print_error(f"FAIL: No post-recovery Topology Discovery was received from {selected_extender} ({rebooted_extender_al_mac})")
            return
        query_count = sum(detail["message_type"] == MSG_TYPE_AP_TOPOLOGY_QUERY for detail in recovery_details)
        response_count = sum(detail["message_type"] == MSG_TYPE_AP_TOPOLOGY_RESPONSE for detail in recovery_details)
        if not query_count or not response_count:
            report_logger.print_error(f"FAIL: Capture contains {query_count} Topology Query CMDU(s) and {response_count} Topology Response CMDU(s)")
            return
        if not any(
            detail["message_type"] == MSG_TYPE_AP_TOPOLOGY_RESPONSE
            and detail["src_mac"] == rebooted_extender_al_mac
            and detail["timestamp"] >= topology_discovery_boundary
            for detail in recovery_details
        ):
            report_logger.print_error(f"FAIL: No post-recovery Topology Response was received from {selected_extender} ({rebooted_extender_al_mac})")
            return
        report_logger.print_success(f"PASS: Capture contains {query_count} Topology Query CMDU(s) and {response_count} Topology Response CMDU(s)")
 
        # Collect neighbor MACs from each valid response before checking enabled devices.
        report_logger.print_step("STEP 8: Validate 1905 Neighbor Device TLVs in Topology Responses")
        if not validate_topology_response_1905_neighbor_device_tlvs(
            recovery_capture,
            8,
            discovery_details=discovery_details,
            recovery_boundary=recovery_boundary,
            responder_al_mac=rebooted_extender_al_mac,
        ):
            return
        recovery_sets = extract_topology_response_1905_neighbor_macs(recovery_capture, start_time=topology_discovery_boundary)
        if not recovery_sets:
            report_logger.print_error("FAIL: Recovery capture contains no valid 1905 Neighbor Device TLV")
            return

        enabled_al_macs = {mac.lower() for mac in expected_devices.values()}
        validation_passed = True
        for response in recovery_sets:
            responder_mac = response["responder_mac"]
            report_logger.print_title(f"Validating Topology Response MID {response['message_id']} ({responder_mac} -> {response['destination_mac']})")
            expected_neighbors = enabled_al_macs - {responder_mac}
            actual_neighbors = response["neighbor_macs"]
            report_logger.print_info(f"INFO: Response MID {response['message_id']} expected neighbors: {sorted(expected_neighbors)}")
            report_logger.print_info(f"INFO: Response MID {response['message_id']} observed neighbors: {sorted(actual_neighbors)}")
            missing_neighbors = sorted(expected_neighbors - actual_neighbors)
            if missing_neighbors:
                report_logger.print_error(f"FAIL: Response MID {response['message_id']} is missing expected neighbor AL MACs: {missing_neighbors}")
                validation_passed = False
        if not validation_passed:
            return
        report_logger.print_success("PASS: Each Topology Response contains all expected neighbor AL MACs")
    except Exception as error:
        report_logger.print_error(f"FAIL: 1905 Neighbor Device TLV validation after Extender reboot failed: {error}")
    finally:
        if capture_started:
            # Stop an unfinished capture so test cleanup does not leave a running session.
            try:
                device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
            except Exception as error:
                report_logger.print_error(f"FAIL: Capture cleanup failed: {error}")
        report_logger.print_test("Exiting Topology Response 1905 Neighbor Device TLV validation after Extender reboot")
