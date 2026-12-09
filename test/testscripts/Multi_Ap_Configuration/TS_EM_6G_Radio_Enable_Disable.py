# Copyright 2026 RDK Management
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
# http://www.apache.org/licenses/LICENSE-2.0

import time
from rdkbmeshzap.common_utils.multi_ap_configuration_utils import validate_agent_traffic
from packet_analyzer.ieee1905_utils import MSG_TYPE_AP_AUTOCONFIGURATION_RENEW
from rdkbmeshzap.common_utils import device_utils, report_logger


def test_em_6g_radio_enable_disable(initialize):
    """Disable the 6 GHz radio and restore it through the Controller GUI."""
    report_logger.print_test("Entering test_em_6g_radio_enable_disable")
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
        for device in devices:
            baseline_states[device] = initialize.get_radio_state(
                device, "radio_6", method="cli"
            )
            if not baseline_states[device]:
                report_logger.print_error(f"FAIL: Baseline 6 GHz radio is not enabled on {device}")
        if not all(baseline_states.values()):
            return
        report_logger.print_info("INFO: Baseline 6 GHz radio is enabled on Controller and Extenders")
        capture_filename = device_utils.start_capture(initialize, "controller", "test_em_6g_radio_enable_disable", 3)
        capture_started = True
        report_logger.print_step("STEP 4: Disable the 6 GHz radio")
        radio_state_needs_restore = True
        try:
            radio_state_applied = initialize.set_6g_radio_state("controller", enable=False, method="gui")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not disable the 6 GHz radio: {error}")
            return
        if not radio_state_applied:
            report_logger.print_error("FAIL: Could not disable the 6 GHz radio: GUI radio-state update returned false")
            return
        report_logger.print_success("PASS: Controller GUI applied 6 GHz radio state: disabled")
        report_logger.print_info("INFO: Waiting 10 seconds for radio-state propagation before checking Controller and Extenders")
        time.sleep(10)
        device_states = {}
        for device in devices:
            device_states[device] = initialize.get_radio_state(
                device, "radio_6", method="cli"
            )
            if device_states[device]:
                report_logger.print_error(f"FAIL: 6 GHz disabled state did not propagate to {device}")
            elif device == "controller":
                report_logger.print_success("PASS: Controller reports the 6 GHz radio is disabled")
            else:
                report_logger.print_success(f"PASS: 6 GHz disabled state propagated to {device}")
        failed_devices = [device for device, state in device_states.items() if state]
        if failed_devices:
            report_logger.print_error(f"FAIL: 6 GHz disabled state did not propagate to {', '.join(failed_devices)}")
            return
        if capture_started:
            report_logger.print_step("STEP 5: Stop and validate the disabled-state packet capture")
            try:
                capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_filename)
                capture_started = False
                validate_agent_traffic(initialize, {extender: capture_path for extender in extenders}, (MSG_TYPE_AP_AUTOCONFIGURATION_RENEW,))
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not collect or validate the disabled-state capture: {error}")
        report_logger.print_success("PASS: All Extenders report the 6 GHz radio is disabled")
    finally:
        if capture_started:
            report_logger.print_step("STEP 5: Stop and validate the disabled-state packet capture")
            try:
                capture_path = device_utils.stop_and_collect_capture(initialize, "controller", capture_filename)
                capture_started = False
                validate_agent_traffic(
                    initialize,
                    {extender: capture_path for extender in extenders},
                    (MSG_TYPE_AP_AUTOCONFIGURATION_RENEW,),
                )
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not collect or validate the disabled-state capture: {error}")
        if radio_state_needs_restore:
            report_logger.print_step("STEP 6: Restore the 6 GHz radio to enabled")
            try:
                radio_restored = initialize.set_6g_radio_state("controller", enable=True, method="gui")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not restore the 6 GHz radio through the GUI: {error}")
            else:
                if not radio_restored:
                    report_logger.print_error("FAIL: Could not restore the 6 GHz radio through the GUI: radio-state update returned false")
                else:
                    report_logger.print_success("PASS: Controller GUI restored the 6 GHz radio to enabled")
                    try:
                        report_logger.print_info("INFO: Waiting 10 seconds for radio-state propagation before checking Controller and Extenders")
                        time.sleep(10)
                        device_states = {}
                        for device in devices:
                            device_states[device] = initialize.get_radio_state(
                                device, "radio_6", method="cli"
                            )
                            if device_states[device]:
                                if device == "controller":
                                    report_logger.print_success("PASS: Controller reports the 6 GHz radio is enabled after restoration")
                                else:
                                    report_logger.print_success(f"PASS: 6 GHz enabled state restored on {device}")
                            else:
                                report_logger.print_error(f"FAIL: 6 GHz enabled state was not restored on {device}")
                        if all(device_states.values()):
                            report_logger.print_success("PASS: All Extenders restored to the enabled radio state")
                    except Exception as error:
                        report_logger.print_error(f"FAIL: Could not verify 6 GHz radio restoration: {error}")
        report_logger.print_test("Exiting test_em_6g_radio_enable_disable")
