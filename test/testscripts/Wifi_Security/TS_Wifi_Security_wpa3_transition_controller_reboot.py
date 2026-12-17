# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import pytest
import time
from rdkbmeshzap.common_utils import report_logger
from wifi_security_utils import (
    common_setup,
    reboot_and_recover_device,
    perform_security_mode_propagation_check,
)

def test_wifi_security_wpa3_transition_controller_reboot(initialize, common_setup):
    """
    Test case for verifying WPA3 Transition security controller reboot.
    """
    step_index = 0
    security_mode_to_verify = "WPA2 WPA3"
    report_logger.print_test(f"Entering test_wifi_security_wpa3_transition_controller_reboot")
    try:
        try:
            (initial_security_mode, supported_sec_modes, wifi_client_device,
             device_and_radio_mapping, ssid, password) = common_setup
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to unpack Wi-Fi security test setup: {error}")
            return
        if initial_security_mode == "WPA3 Transition":
            report_logger.print_info("INFO: Security mode is already WPA3 transition.")
        else:
            if "WPA3 Transition" not in supported_sec_modes:
                report_logger.print_info("INFO: WPA3 Transition security is not supported, skipping the test")
                pytest.skip("invalid security mode")
            else:
                report_logger.print_info("INFO: WPA3 Transition security is supported")

            step_index += 1
            report_logger.print_step(f"STEP {step_index}: setting security mode to : WPA3 Transition")
            try:
                initialize.set_security_mode("controller", "WPA3 Transition")
                report_logger.print_success(f"PASS: Successfully set security mode to WPA3 Transition")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to set security mode: {e}")
                return

            step_index += 1
            report_logger.print_step(f"STEP {step_index}: Verifying that the security mode has been set correctly")
            try:
                security_mode = initialize.get_security_mode("controller")
                if security_mode != "WPA3 Transition":
                    report_logger.print_error(f"FAIL: Security mode verification failed. Expected: 'WPA3 Transition', Actual: '{security_mode}'")
                    return
                report_logger.print_success(f"PASS: Security mode verified successfully: {security_mode}")
            except Exception as e:
                report_logger.print_error(f"FAIL: Failed to get security mode: {e}")
                return

       #getting controller and radio mapping from the all device and radio mapping
        controller_and_radio_mapping = {}
        for device, radio_info in device_and_radio_mapping.items():
            if "controller" in device:
                for radio_type, bssid in list(radio_info.items()):
                    if device not in controller_and_radio_mapping:
                        controller_and_radio_mapping[device] = {}
                    controller_and_radio_mapping[device][radio_type] = bssid
        if not controller_and_radio_mapping:
            report_logger.print_error("FAIL: controller is not found for security verification")
            return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation for WPA3 Transition security")
        time.sleep(60)
        perform_security_mode_propagation_check(initialize, controller_and_radio_mapping, security_mode_to_verify, wifi_client_device)
        if not controller_and_radio_mapping:
            report_logger.print_error("FAIL: Security mode propagation check failed for controller.")
            return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Rebooting and Recovering the device : controller")
        reboot_and_recovery_status = reboot_and_recover_device(initialize, "controller", recovery_type="controller")
        if not reboot_and_recovery_status:
            return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Verifying security mode persistance for WPA3 Transition security after controller reboot")
        perform_security_mode_propagation_check(initialize, controller_and_radio_mapping, security_mode_to_verify, wifi_client_device)
        if not controller_and_radio_mapping:
            report_logger.print_error("FAIL: Security mode propagation check failed for controller.")
            return        

    finally:
        report_logger.print_test("Exiting test_wifi_security_wpa3_transition_controller_reboot")