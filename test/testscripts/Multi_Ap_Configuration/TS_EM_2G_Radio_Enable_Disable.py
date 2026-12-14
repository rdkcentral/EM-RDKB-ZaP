# Copyright 2026 RDK Management
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
# http://www.apache.org/licenses/LICENSE-2.0

import time
from rdkbmeshzap.common_utils.multi_ap_configuration_utils import validate_agent_traffic
from packet_analyzer.ieee1905_utils import MSG_TYPE_AP_AUTOCONFIGURATION_RENEW
from rdkbmeshzap.common_utils import device_utils, report_logger

def test_em_2g_radio_enable_disable(initialize):
    """Disable the 2.4 GHz radio and restore it through the Controller GUI."""
    report_logger.print_test("Entering test_em_2g_radio_enable_disable")
    radio_state_needs_restore = False
    capture_started = False
    capture_filename = None
    try:
        report_logger.print_step("STEP 1: Identify enabled Extenders")
        extenders = device_utils.get_enabled_extenders(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled Extenders are configured for radio-state validation")
            return
        report_logger.print_info(f"INFO: Found {len(extenders)} enabled Extender(s)")
        devices = ["controller"] + extenders
        report_logger.print_step("STEP 2: Verify baseline radio state on Controller and Extenders")
        baseline_states = {}
        baseline_read_failures = []
        for device in devices:
            try:
                baseline_states[device] = initialize.get_radio_state( device, "radio_2_4", method="cli" )
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not read baseline 2.4 GHz radio state on {device}: {error}")
                baseline_read_failures.append(device)
                continue
            if not baseline_states[device]:
                report_logger.print_error(f"FAIL: No active 2.4 GHz link found on {device}'s configured MLD interface")
        if baseline_read_failures or not all(baseline_states.values()):
            return
        report_logger.print_info("INFO: Baseline 2.4 GHz link is active on the configured MLD interfaces of the Controller and Extenders")
        report_logger.print_step("STEP 3: Start packet capture on the Controller")
        capture_filename = device_utils.start_capture(initialize, "controller", "test_em_2g_radio_enable_disable", 3)
        capture_started = True
        report_logger.print_step("STEP 4: Disable the 2.4 GHz radio")
        radio_state_needs_restore = True
        try:
            radio_state_applied = initialize.set_radio_state("controller", "2g", enable=False, method="gui")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not disable the 2.4 GHz radio: {error}")
            return
        if not radio_state_applied:
            report_logger.print_error("FAIL: Could not disable the 2.4 GHz radio: GUI radio-state update returned false")
            return
        report_logger.print_success("PASS: Controller GUI applied 2.4 GHz radio state: disabled")
        report_logger.print_info("INFO: Waiting 10 seconds for radio-state propagation before checking Controller and Extenders")
        time.sleep(10)
        device_states = {}
        state_read_failures = []
        for device in devices:
            try:
                device_states[device] = initialize.get_radio_state( device, "radio_2_4", method="cli" )
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not read 2.4 GHz radio state on {device}: {error}")
                state_read_failures.append(device)
                continue
            if device_states[device]:
                report_logger.print_error(f"FAIL: Active 2.4 GHz link is still present on {device}'s configured MLD interface after radio disable")
            else:
                report_logger.print_success(f"PASS: No active 2.4 GHz link found on {device.capitalize()}'s configured MLD interface after radio disable")
        failed_devices = [device for device, state in device_states.items() if state]
        failed_devices.extend(state_read_failures)
        if failed_devices:
            report_logger.print_error(f"FAIL: 2.4 GHz disabled state failed or could not be verified on {', '.join(failed_devices)}")
            return
        if capture_started:
            report_logger.print_step("STEP 5: Stop and validate the disabled-state packet capture")
            try:
                capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_filename)
                capture_started = False
                validate_agent_traffic(initialize, {extender: capture_path for extender in extenders}, (MSG_TYPE_AP_AUTOCONFIGURATION_RENEW,))
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not collect or validate the disabled-state capture: {error}")
        report_logger.print_success("PASS: No active 2.4 GHz link found on the configured MLD interfaces of all Extenders after radio disable")
    finally:
        if capture_started:
            report_logger.print_step("STEP 5: Stop and validate the disabled-state packet capture")
            try:
                capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_filename)
                capture_started = False
                validate_agent_traffic(initialize, {extender: capture_path for extender in extenders}, (MSG_TYPE_AP_AUTOCONFIGURATION_RENEW,))
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not collect or validate the disabled-state capture: {error}")
        if radio_state_needs_restore:
            report_logger.print_step("STEP 6: Restore the 2.4 GHz radio to enabled")
            try:
                radio_restored = initialize.set_radio_state("controller", "2g", enable=True, method="gui")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the 2.4 GHz radio through the GUI: {error}")
            else:
                if not radio_restored:
                    report_logger.print_error("FAIL: Could not restore the 2.4 GHz radio through the GUI: radio-state update returned false")
                else:
                    report_logger.print_success("PASS: Controller GUI restored the 2.4 GHz radio to enabled")
                    try:
                        report_logger.print_info("INFO: Waiting 10 seconds for radio-state propagation before checking Controller and Extenders")
                        time.sleep(10)
                    except Exception as error:
                        report_logger.print_error(f"FAIL: Could not wait for radio-state propagation before verifying restored 2.4 GHz MLD links: {error}")
                    else:
                        for device in devices:
                            try:
                                device_state = initialize.get_radio_state( device, "radio_2_4", method="cli" )
                                if device_state:
                                    report_logger.print_success(f"PASS: Active 2.4 GHz link found on {device}'s configured MLD interface after restoration")
                                else:
                                    report_logger.print_error(f"FAIL: No active 2.4 GHz link found on {device}'s configured MLD interface after restoration")
                            except Exception as error:
                                report_logger.print_error(f"FAIL: Could not verify restored 2.4 GHz MLD link state on {device}: {error}")
                                continue
        report_logger.print_test("Exiting test_em_2g_radio_enable_disable")
