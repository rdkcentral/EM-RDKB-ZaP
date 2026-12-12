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

import re
import time
from rdkbmeshzap.common_utils import device_utils, report_logger
from rdkbmeshzap.common_utils.client_utils import verify_security_mode
from rdkbmeshzap.common_utils.recovery_utils import recover_device
import pytest

NMCLI_SCAN_RETRY_LIMIT = 6

@pytest.fixture(autouse=True)
def common_setup(initialize):
    """
    Syntax: common_setup(initialize)
    Description: Collect common Wi-Fi security test data from the controller,
                 enabled client, and mesh devices.
    Parameters: initialize - Testbed initialization and database interface.
    Yield Value: A tuple containing the controller's current security mode,
                 supported security modes, selected Wi-Fi client device,
                 controller/extender 2.4 GHz and 5 GHz BSSIDs, and the
                 controller SSID and password. Restores the initial controller
                 security mode during teardown if changed.
    Example: common_setup(initialize)
    """
    report_logger.print_info("INFO: getting current security mode")
    current_security_mode = initialize.get_security_mode("controller")
    try:
        report_logger.print_success(f"PASS: Current security mode retrieved successfully: {current_security_mode}")
        report_logger.print_info("INFO: getting supported security modes")
        supported_security_modes = initialize.get_supported_security_modes("controller")
        report_logger.print_success(f"PASS: Supported security modes retrieved successfully: {supported_security_modes}")
        report_logger.print_info("INFO: getting enabled Wi-Fi clients")
        enabled_clients = device_utils.get_enabled_clients(initialize)
        if not enabled_clients:
            raise RuntimeError("No enabled Wi-Fi client devices found")
        report_logger.print_success(f"PASS: Enabled Wi-Fi clients retrieved successfully: {enabled_clients}")
        device_bssids = {}
        report_logger.print_info("INFO: getting test bed BSSIDs")
        for device in initialize.get_testbed_devices():
            if device == "controller" or re.fullmatch(r"extender\d+", device.strip()):
                device_bssids[device] = {
                    "2g_radio_mac": initialize.read_from_database(device, "2g_radio_mac"),
                    "5g_radio_mac": initialize.read_from_database(device, "5g_radio_mac"),
                }
        if not device_bssids:
            raise RuntimeError("No BSSIDs found for test bed devices")
        report_logger.print_success("PASS: BSSIDs for test bed devices retrieved successfully")
        report_logger.print_info("INFO: getting SSID and password from controller")
        ssid = initialize.get_ssid("controller", "2g_ssid_index", 'de')
        password = initialize.get_fronthaul_password("controller", "gui")
        report_logger.print_success(f"PASS: Retrieved SSID: {ssid} and password from controller")
        yield (
            current_security_mode,
            supported_security_modes,
            enabled_clients[0],
            device_bssids,
            ssid,
            password,
        )
    finally:
        report_logger.print_info("INFO: Cleaning up Wi-Fi security test")
        try:
            final_security_mode = initialize.get_security_mode("controller")
        except Exception as error:
            report_logger.print_error(f"FAIL: Failed to get security mode during cleanup: {error}")
            raise
        if final_security_mode != current_security_mode:
            report_logger.print_info("INFO: Reverting security mode to initial value")
            try:
                initialize.set_security_mode("controller", current_security_mode)
                report_logger.print_info(f"INFO: Successfully set security mode to "f"{current_security_mode}")
            except Exception as error:
                report_logger.print_error(f"FAIL: Failed to revert security mode: {error}")
                raise

def verify_security_mode_propagation(initialize, radio_type, bssid, expected_security_mode, wifi_client_device):
    """
    Syntax : verify_security_mode_propagation(initialize, radio_type, bssid, expected_security_mode, wifi_client_device)
    Description : Verifies the propagation of the expected security mode for the specified BSSID.
    Parameters :
        initialize : Initialization object for interacting with the test bed.
        radio_type : The radio type of the BSSID.
        bssid : The BSSID to verify.
        expected_security_mode : The expected security mode to verify.
        wifi_client_device : The Wi-Fi client device used for scanning.
    Return Value: True if the security mode is verified successfully, False otherwise.
    """
    for attempt in range(1, NMCLI_SCAN_RETRY_LIMIT):
            try:
                nmcli_scan_output = initialize.get_nmcli_scan_output(wifi_client_device)
            except Exception as error:
                if attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                    report_logger.print_info(f"INFO: exception occurred: {error}.  Retrying({attempt})...")
                    initialize.set_client_radio_state(wifi_client_device,0)
                    time.sleep(3)
                    initialize.set_client_radio_state(wifi_client_device,1)
                    time.sleep(60)
                    continue
                else:
                    report_logger.print_error(f"FAIL: Scan attempt {attempt} failed for {bssid}. Error: {error}")
                    return False
            try:
                result, actual_security_mode = verify_security_mode(nmcli_scan_output,bssid,expected_security_mode)
                if result:
                    report_logger.print_success(f"PASS: {radio_type} security mode verified successfully: {actual_security_mode}")
                    return True
                elif attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                    report_logger.print_info(f"INFO: Security mode verification invalid. Retrying({attempt})... ")
                    initialize.set_client_radio_state(wifi_client_device,0)
                    time.sleep(3)
                    initialize.set_client_radio_state(wifi_client_device,1)
                    time.sleep(60)
                    continue
                else:
                    report_logger.print_error(f"FAIL: security mode verification failed for the bssid {bssid}. Expected: '{expected_security_mode}', Actual: '{actual_security_mode}'")
                    return False
            except Exception as error:
                if attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                    report_logger.print_info(f"INFO: exception occurred: {error}. Retrying({attempt})...")
                    initialize.set_client_radio_state(wifi_client_device,0)
                    time.sleep(3)
                    initialize.set_client_radio_state(wifi_client_device,1)
                    time.sleep(60)
                    continue
                else:
                    report_logger.print_error(f"FAIL: Failed to verify security mode for the bssid {bssid} after {NMCLI_SCAN_RETRY_LIMIT - 1} attempts: {error}")
                    return False

def connect_client_to_bssid(initialize, wifi_client_device, ssid, password, radio_type, bssid, step_index):
    """
    Syntax: connect_client_to_bssid(initialize, wifi_client_device, ssid, password, radio_type, bssid, step_index)
    Description: Connects a WiFi client to a single BSSID and returns whether the connection succeeded.
    Parameters:
        initialize : Test initialization object.
        wifi_client_device : Client device name.
        ssid : SSID to connect to.
        password : Password for the SSID.
        radio_type : Radio type of the BSSID.
        bssid : BSSID to connect to.
        step_index : Step index for logging purposes.
    Return Value:
        True if the client connected to the BSSID, False otherwise.
    """
    try:
        initialize.remove_all_wifi_connections(wifi_client_device)
        time.sleep(10)
    except Exception as ERR:
        report_logger.print_error(f"FAIL: Failed to remove all WiFi connections for {wifi_client_device}: {ERR}")
        return False
    for attempt in range(1, NMCLI_SCAN_RETRY_LIMIT):
        try:
            initialize.connect_client_to_ssid(wifi_client_device,ssid,password,bssid)
            report_logger.print_success(f"PASS: {wifi_client_device} connected to SSID {ssid} through {radio_type} radio ({bssid})")
            return True
        except Exception as ERR:
            if attempt < NMCLI_SCAN_RETRY_LIMIT - 1:
                report_logger.print_info(f"INFO: exception occurred: {ERR}")
                report_logger.print_info(f"INFO: Connection attempt {attempt} failed for {wifi_client_device}. Retrying({attempt})...")
                try:
                    initialize.remove_all_wifi_connections(wifi_client_device)
                    time.sleep(10)
                except Exception as ERR:
                    report_logger.print_error(f"FAIL: Failed to remove all WiFi connections for {wifi_client_device}: {ERR}")
                    continue
            else:
                report_logger.print_error(f"FAIL: Failed to connect {wifi_client_device} to SSID {ssid} through {radio_type} radio ({bssid}) after {NMCLI_SCAN_RETRY_LIMIT - 1} attempts: {ERR}")
    report_logger.print_error(f"FAIL: Exhausted all connection attempts for {wifi_client_device} to SSID {ssid} through {radio_type} radio ({bssid})")
    return False

def reboot_and_recover_device(initialize, device, recovery_type):
    """
    syntax: reboot_and_recover_device(initialize, device)
    Description: Reboots the specified  device and waits for it to recover.
    parameters:
        initialize: The initialization object used to interact with the device.
        device: The device to reboot and recover.
        recovery_type: The type of recovery to perform after reboot.
    Returns:
        True if the device successfully rebooted and successfully recovers after reboot, False otherwise.
    """
    recovery_result = {}
    cycle_start = time.monotonic()
    try:
        pre_reboot_boot_id = initialize.get_device_boot_id("controller", method="cli")
        initialize.reboot_device(device,method = "cli")
        report_logger.print_success(f"PASS: Successfully rebooted the device : {device}")
    except Exception as e:
        report_logger.print_error(f"FAIL: Failed to reboot the device : {device}: {e}")
        return False
    report_logger.print_info(f"INFO: Waiting for the device {device} to recover")
    time.sleep(3)
    try:
        recover_status = recover_device(initialize, device, cycle_start, recovery_result, recovery_type, pre_reboot_boot_id=pre_reboot_boot_id)
    except Exception as e:
        report_logger.print_error(f"FAIL: Failed to recover the device: {e}")
        return False
    if isinstance(recover_status, Exception) or not recover_status:
        report_logger.print_error(f"FAIL: {device} recovery failed.")
        return False
    else:
        report_logger.print_success(f"PASS: {device} successfully rebooted and recovered after reboot.")
        return True

def build_bssid_db(device_bssids, devices):
    """
    syntax: build_bssid_db(device_bssids, devices)
    Description: Builds the per-BSSID tracking structure used by multi-stage BSSID tests.
    parameters:
        device_bssids: Dictionary mapping devices to their radio types and BSSIDs.
        devices: List of devices to include in the BSSID database.
    Returns:
        Dictionary mapping devices to their radio types and BSSIDs, with an additional "failed_stage" field initialized to None.
    """
    return {
        device: {
            radio_type: {"bssid": bssid, "failed_stage": None}
            for radio_type, bssid in device_bssids[device].items()
        }
        for device in devices
    }

def get_available_radio_details(bssid_db):
    """
    syntax: get_available_radio_details(bssid_db)
    Description: Returns (device, radio_type, bssid) for every BSSID that has not failed a stage yet.
    parameters:
        bssid_db: Dictionary mapping extenders to their radio types and BSSIDs, with an additional "failed_stage" field.
    Returns:
        List of tuples (device, radio_type, bssid) for BSSIDs that have not failed any stage.
    """
    return [
        (device, radio_type, radio_info["bssid"])
        for device, radios in bssid_db.items()
        for radio_type, radio_info in radios.items()
        if radio_info["failed_stage"] is None
    ]

def mark_bssid_failed(bssid_db, extender, radio_type, stage):
    """
    syntax: mark_bssid_failed(bssid_db, extender, radio_type, stage)
    Description: Marks a BSSID as failed for a specific stage.
    parameters:
        bssid_db: Dictionary mapping extenders to their radio types and BSSIDs, with an additional "failed_stage" field.
        extender: The extender containing the BSSID that failed.
        radio_type: The radio type of the BSSID that failed.
        stage: The stage at which the BSSID failed.
    Returns:
        None
    """
    radio_info = bssid_db[extender][radio_type]
    radio_info["failed_stage"] = stage

def log_bssid_summary(bssid_db):
    """
    syntax: log_bssid_summary(bssid_db)
    Description: Logs the final pass/fail stage for every tracked BSSID.
    parameters:
        bssid_db: Dictionary mapping extenders to their radio types and BSSIDs, with an additional "failed_stage" field.
    Returns:
        None
    """
    report_logger.print_info("INFO: ===== BSSID stage summary =====")
    for extender, radios in bssid_db.items():
        for radio_type, radio_info in radios.items():
            if radio_info["failed_stage"] is None:
                report_logger.print_success(f"PASS: {extender} ({radio_type}) {radio_info['bssid']} passed all stages")
            else:
                report_logger.print_error(f"FAIL: {extender} ({radio_type}) {radio_info['bssid']} failed at stage '{radio_info['failed_stage']}'")

