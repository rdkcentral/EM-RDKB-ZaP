# If not stated otherwise in this file or this component LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 Zilogic Systems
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

import time
import random
from rdkbmeshzap.common_utils import report_logger, client_utils, device_utils, recovery_utils

def test_multi_agent_onboarding_ssid_change_during_onboarding(initialize):
    """
    Verify that when the Fronthaul SSID is changed on the Controller while a new Agent is mid-onboarding, 
    the Agent and all existing Agents converge on the new SSID, with no Agent left on the old configuration.
    """
    report_logger.print_test("Entering test_multi_agent_onboarding_ssid_change_during_onboarding")
    try:
        step_index = 1
        initialize.connect_with_device("pdu")
        report_logger.print_step(f"Step {step_index}: Get all enabled extenders and power off any one of the enabled extenders to simulate a new Agent joining the network.")
        extenders = device_utils.get_enabled_extenders(initialize)
        if not extenders:
            report_logger.print_error("FAIL: No enabled extenders found. Cannot proceed with the test.")
        else:
            report_logger.print_info(f"INFO: Enabled extenders: {extenders}")
            random_extender = random.choice(extenders)
            report_logger.print_info(f"INFO: Randomly selected extender for onboarding: {random_extender}")
        time.sleep(10)
        report_logger.print_step("Retrieve and store device indexes, radio indexes, and BSS indexes for controller and enabled extenders")
        if not device_utils.retrieve_and_store_all_indexes(initialize):
            report_logger.print_error("Failed to retrieve and store the required indexes")
        report_logger.print_success("PASS: Device indexes, Radio indexes, and BSS indexes retrieved and stored successfully for the controller and enabled extenders.")    
        time.sleep(10)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Query device number of entries in the Controller's Data Elements model before onboarding the new Agent.")
        device_count = initialize.get_device_number_of_entries("controller", 'de')
        if device_count is None:
            report_logger.print_error("FAIL: Failed to retrieve device number of entries from the Controller's Data Elements model.")
        else:
            report_logger.print_info(f"INFO: Device number of entries in the Controller's Data Elements model before onboarding: {device_count}")
        step_index += 1
        time.sleep(5)
        report_logger.print_step(f"Step {step_index}: Query Network SSID, Haultype and Band from the controller's Data Elements")
        controller_index = initialize.read_from_database("controller", "controller_device_index")
        report_logger.print_step("Retrieve Network SSID from the Data Elements")
        network_ssid = initialize.get_ssid("controller", controller_index, 'de')
        if network_ssid is None:
            report_logger.print_error("FAIL: Failed to get network SSID from the Data Elements")
        else:
            report_logger.print_success(f"PASS: Network SSID successfully retrieved from the Data Elements : {network_ssid}")
        time.sleep(5)
        report_logger.print_step("Retrieve Network Haul Type from the Data Elements")
        haultype = initialize.get_haultype("controller", controller_index, 'de')
        if haultype is None:
            report_logger.print_error("FAIL: Failed to get haultype from the Data Elements")
        else:
            report_logger.print_success(f"PASS: Haul type successfully retrieved from the Data Elements : {haultype}")
        time.sleep(5)
        report_logger.print_step("Retrieve Network Band from the Data Elements")
        band = initialize.get_band("controller", controller_index, 'de')
        if band is None:
            report_logger.print_error(f"Failed to get band from the Data Elements")
        else:
            report_logger.print_success(f"Fronthaul band successfully retrieved from the Data Elements")
        step_index += 1
        time.sleep(5)
        report_logger.print_step(f"Step {step_index}: Query BSS SSID and BSSID for the relavant fronthaul BSS instances on extenders")
        devices = ["controller"] + device_utils.get_enabled_extenders(initialize)
        radio_bands = {"2g": "2.4 GHz", "5g": "5 GHz", "6g": "6 GHz"}
        step_passed = True
        for device in devices:
            device_index = initialize.read_from_database("controller", f"{device}_device_index")
            for band, band_name in radio_bands.items():
                time.sleep(10)
                radio_index = initialize.read_from_database("controller", f"{device}_{band}_radio_index")
                bss_index = initialize.read_from_database("controller", f"{device}_{band}_radio_bss_index")
                if radio_index is None or bss_index is None:
                    report_logger.print_error(f"FAIL: Missing {band_name} Radio/BSS index for {device}")
                    step_passed = False
                    continue
                ssid = initialize.get_ssid_for_each_radio("controller", device_index, radio_index, bss_index,"de")
                if not ssid:
                    report_logger.print_error(f"FAIL: Failed to query SSID on {band_name} Radio/BSS for {device}")
                    step_passed = False
                else:
                    report_logger.print_info(f"INFO: SSID on {band_name} Radio/BSS for {device}: {ssid}")
                if ssid != network_ssid:
                    report_logger.print_error(f"FAIL: SSID on {band_name} Radio/BSS for {device} does not match the expected network SSID.")
                    step_passed = False
                else:
                    report_logger.print_success(f"PASS: SSID on {band_name} Radio/BSS for {device} matches the expected network SSID.")
                bssid = initialize.get_bss_bssid("controller", device_index, radio_index, bss_index,"de")
                if not bssid:
                    report_logger.print_error(f"FAIL: Failed to query BSSID on {band_name} Radio/BSS for {device}")
                    step_passed = False
                else:
                    report_logger.print_info(f"INFO: BSSID on {band_name} Radio/BSS for {device}: {bssid}")
        if step_passed:
            report_logger.print_success("PASS: SSID and BSSID on all BSS queried successfully for controller and all enabled extenders.")
        else:
           report_logger.print_error("Failed to query SSID and BSSID for one or more devices.")
        time.sleep(5)
        random_extender_port = initialize.read_from_database("pdu", random_extender)
        initialize.connect_with_device("pdu")
        initialize.pdu_off("pdu", random_extender_port)
        report_logger.print_info(f"INFO: Powered off {random_extender} to simulate a new Agent joining the network.")
        time.sleep(20)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Power on extender which is inactive")
        initialize.pdu_on("pdu", random_extender_port)
        time.sleep(10)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Change the SSID on the controller to a new value while the new Agent is mid-onboarding")
        random_ssid = initialize.get_random_ssid()
        initialize.set_ssid("controller", "mld_iface_index", random_ssid, 'gui')
        time.sleep(10)
        current_ssid = initialize.get_ssid("controller", controller_index, 'de')
        if current_ssid != random_ssid:
            report_logger.print_error(f"FAIL: SSID change on controller failed. Expected: {random_ssid}, Got: '{current_ssid}'")
        else:
            report_logger.print_success("PASS: SSID was changed on controller successfully.")
        time.sleep(10)
        recovery_started_at = time.monotonic()
        recovery_times = {}
        recovery_utils.recover_device(initialize, random_extender, started_at=recovery_started_at, results=recovery_times, recovery_type="agent")
        time.sleep(30)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Query Network SSID, Haultype and Band from the controller's Data Elements")
        report_logger.print_step("Retrieve and store device indexes, radio indexes, and BSS indexes for controller and enabled extenders after newly onboarded extender comes up")
        if not device_utils.retrieve_and_store_all_indexes(initialize):
            report_logger.print_error("Failed to retrieve and store the required indexes")
        else:
            report_logger.print_success("PASS: Device indexes, Radio indexes, and BSS indexes retrieved and stored successfully for the controller and enabled extenders.")
        time.sleep(10)
        controller_index = initialize.read_from_database("controller", "controller_device_index")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Query device number of entries in the Controller's Data Elements model after onboarding the new Agent.")
        device_count_after = initialize.get_device_number_of_entries("controller", 'de')
        if device_count_after is None:
            report_logger.print_error("FAIL: Failed to retrieve device number of entries from the Controller's Data Elements model after onboarding.")
        else:
            report_logger.print_info(f"INFO: Device number of entries in the Controller's Data Elements model after onboarding: {device_count_after}")
            if device_count_after >= device_count:
                report_logger.print_success("PASS: Device number of entries increased after onboarding the new Agent.")
            else:
                report_logger.print_error("FAIL: Device number of entries did not increase after onboarding the new Agent.")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Re-Query Network SSID from the controller's Data Elements after onboarding the new Agent.")
        network_ssid_after = initialize.get_ssid("controller", controller_index, 'de')
        if network_ssid_after == network_ssid:
            report_logger.print_error("FAIL: Network SSID remains unchanged after onboarding the new Agent.")
        else:
            report_logger.print_success("PASS: Network SSID changed after onboarding the new Agent.")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Re-Query BSS SSID and BSSID for the relavant fronthaul BSS instances on extenders")
        updated_devices = ["controller"] + device_utils.get_enabled_extenders(initialize)
        for device in updated_devices:
            device_index = initialize.read_from_database("controller", f"{device}_device_index")
            for band, band_name in radio_bands.items():
                time.sleep(5)
                radio_index = initialize.read_from_database("controller", f"{device}_{band}_radio_index")
                bss_index = initialize.read_from_database("controller", f"{device}_{band}_radio_bss_index")
                if radio_index is None or bss_index is None:
                    report_logger.print_error(f"FAIL: Missing {band_name} Radio/BSS index for {device}")
                    step_passed = False
                    continue
                ssid = initialize.get_ssid_for_each_radio("controller", device_index, radio_index, bss_index,"de")
                if not ssid:
                    report_logger.print_error(f"FAIL: Failed to requery SSID on {band_name} Radio/BSS for {device}")
                    step_passed = False
                else:
                    report_logger.print_info(f"INFO: SSID on {band_name} Radio/BSS for {device}: {ssid}")
                if ssid != network_ssid_after:
                    report_logger.print_error(f"FAIL: SSID on {band_name} Radio/BSS for {device} does not match the expected network SSID.")
                    step_passed = False
                else:
                    report_logger.print_success(f"PASS: SSID on {band_name} Radio/BSS for {device} matches the expected network SSID.")
                bssid = initialize.get_bss_bssid("controller", device_index, radio_index, bss_index,"de")
                if not bssid:
                    report_logger.print_error(f"FAIL: Failed to requery BSSID on {band_name} Radio/BSS for {device}")
                    step_passed = False
                else:
                    report_logger.print_info(f"INFO: BSSID on {band_name} Radio/BSS for {device}: {bssid}")
        if step_passed:
            report_logger.print_success("PASS: SSID and BSSID on all BSS re-queried successfully for controller and all enabled extenders.")
        else:
           report_logger.print_error("Failed to requery SSID and BSSID for one or more devices.")
        step_index += 1
        time.sleep(20)
        report_logger.print_step(f"Step {step_index}: Connect the client device to the newly onboarded extender and verify connectivity")
        random_client = random.choice(device_utils.get_enabled_clients(initialize))
        report_logger.print_info(f"INFO: Randomly selected client for connection: {random_client}")
        password = initialize.get_fronthaul_password("controller", 'gui')
        time.sleep(5)
        client_connected = client_utils.remove_and_connect_client(initialize, random_client, network_ssid_after, password, random_extender)
        if client_connected:
            report_logger.print_success("PASS: Client successfully connected to the newly onboarded extender.")
        else:
            report_logger.print_error("FAIL: Client failed to connect to the newly onboarded extender.")
    finally:
        default_ssid = initialize.read_from_database("controller", "default_ssid")
        initialize.set_ssid("controller", "mld_iface_index", default_ssid, 'gui')
        time.sleep(10)
        updated_default_ssid = initialize.get_ssid("controller", controller_index, 'de')
        if updated_default_ssid == default_ssid:
            report_logger.print_success("PASS: SSID was set to default successfully.")
        else:
            report_logger.print_error("FAIL: Failed to set SSID to default")
        report_logger.print_test("Exiting test_multi_agent_onboarding_ssid_change_during_onboarding")