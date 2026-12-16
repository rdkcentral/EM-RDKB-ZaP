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
from rdkbmeshzap.common_utils import report_logger
from rdkbmeshzap.common_utils.client_utils import remove_and_connect_client
import time
from wifi_security_utils import common_setup, perform_security_mode_propagation_check, security_mode_to_string

def test_wifi_security_wpa3_transition_propagation(initialize, common_setup):
    """
    Test case for verifying wpa3_transition security propagation.
    """
    step_index = 0
    security_mode_to_verify = "WPA2 WPA3" #symbol indicates wpa3_transition security
    report_logger.print_test(f"Entering test_wifi_security_wpa3_transition_propagation")
    try:
        try:
            (initial_security_mode, supported_sec_modes, wifi_client_device,
             device_and_radio_mapping, ssid, password) = common_setup
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to unpack Wi-Fi security test setup: {error}")
            return
        if initial_security_mode == "WPA3 Transition":
            report_logger.print_info("INFO: Security mode is already WPA3 Transition.")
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

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Verifying security mode propagation on each Device")
        time.sleep(60)
        perform_security_mode_propagation_check(initialize, device_and_radio_mapping, security_mode_to_verify, wifi_client_device)
        if not device_and_radio_mapping:
            report_logger.print_error(f"FAIL: None of the Devices are updated with security mode : {security_mode_to_string(security_mode_to_verify)}")
            return

        step_index += 1
        report_logger.print_step(f"STEP {step_index}: Connecting Wi-Fi client to WPA3 Transition network")
        for device, radio_info in device_and_radio_mapping.items():
            for _, bssid in radio_info.items():
                remove_and_connect_client(initialize, wifi_client_device, ssid, password, device, bssid)

    finally:
        report_logger.print_test("Exiting test_wifi_security_wpa3_transition_propagation")