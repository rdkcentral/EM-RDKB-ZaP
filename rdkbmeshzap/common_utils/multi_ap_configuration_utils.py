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

import random
import re
import secrets
import string
import time
from packet_analyzer.packet_dissector import *
from packet_analyzer.ieee1905_utils import *
from packet_analyzer.message_verify import get_message_type_name
from rdkbmeshzap.common_utils import device_utils, report_logger

PROFILE_NAME = "Home Network"
CONFIGURATION_PARAMETERS = ("ssid", "channel_2_4", "channel_5", "channel_6")
CONFIGURATION_PROPAGATION_TIMEOUT_SEC = 60
CONFIGURATION_POLL_INTERVAL_SEC = 5
CONFIGURATION_CHANNEL_BANDS = {
    "channel_2_4": "2.4",
    "channel_5": "5",
    "channel_6": "6",
}
RADIO_STATE_PARAMETERS = { "radio_2_4": ("2g", "2.4 GHz"), "radio_5": ("5g", "5 GHz"), "radio_6": ("6g", "6 GHz")}
EXPECTED_MLD_LINK_COUNT = 3
MLD_LINK_STATE_TIMEOUT_SEC = 60
MLD_LINK_STATE_POLL_INTERVAL_SEC = 5
CHANNEL_CHANGE_VALIDATION_MESSAGE_TYPES = (
    MSG_TYPE_CHANNEL_SELECTION_REQUEST,
    MSG_TYPE_CHANNEL_SELECTION_RESPONSE,
    MSG_TYPE_OPERATING_CHANNEL_REPORT,
)
CHANNEL_CHANGE_VALIDATION_MESSAGE_TLV_TYPES = {
    MSG_TYPE_CHANNEL_SELECTION_REQUEST: TLV_TYPE_CHANNEL_PREFERENCE,
    MSG_TYPE_CHANNEL_SELECTION_RESPONSE: TLV_TYPE_CHANNEL_SELECTION_RESPONSE,
    MSG_TYPE_OPERATING_CHANNEL_REPORT: TLV_TYPE_OPERATING_CHANNEL,
}

def get_random_password() -> str:
    """
    Syntax: get_random_password()
    Description: Generate a cryptographically secure, 20-character password
                 containing ASCII letters and digits.
    Parameters: None.
    Return Value: A randomly generated password string.
    Example: get_random_password()
    """
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(20))

def get_mld_link_present(initialize, device: str, expected_link_count: int = EXPECTED_MLD_LINK_COUNT) -> bool:
    """
    Syntax: get_mld_link_present(initialize, device, expected_link_count=EXPECTED_MLD_LINK_COUNT)
    Description: Check whether a device's configured MLD interface reports the expected number of active links.
    Parameters:
        initialize - Testbed initialization and device interface.
        device - Device name, such as 'controller' or 'extender1'.
        expected_link_count - Number of active links expected on the interface.
    Return Value: True if the reported active-link count matches the expected count.
    Example: get_mld_link_present(initialize, "controller")
    """
    iw_dev_output = initialize.get_iw_dev_info(device)
    mld_interface = device_utils.get_fronthaul_interface(initialize, device)
    mld_info = initialize.get_iw_interface_details(device, mld_interface, iw_dev_output=iw_dev_output)
    active_link_count = sum(
        1
        for line in mld_info["lines"]
        if re.search(r"\bchannel\s+\d+\s+\(\d+\s+MHz\)", line)
    )
    return active_link_count == expected_link_count

def wait_for_mld_link_state(initialize, expected_link_count: int) -> bool:
    """
    Poll until the Controller reports the expected number of active MLD links.
    """
    deadline = time.monotonic() + MLD_LINK_STATE_TIMEOUT_SEC
    while True:
        if get_mld_link_present(initialize, "controller", expected_link_count=expected_link_count):
            return True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(MLD_LINK_STATE_POLL_INTERVAL_SEC, remaining))

def validate_agent_traffic( initialize, capture_paths, message_types, message_tlv_types=None ):
    """
    Syntax: validate_agent_traffic(initialize, capture_paths, message_types, message_tlv_types=None)
    Description: Validate IEEE 1905 CMDUs in packet captures for the Controller
                 and Extenders. Without a TLV mapping, at least one requested
                 message type must be present for each Extender. With a mapping,
                 every requested message type and its configured TLV are checked.
    Parameters:
        initialize - Testbed initialization and device interface.
        capture_paths - Mapping of Extender names to packet-capture paths.
        message_types - Iterable of IEEE 1905 CMDU message-type values to check.
        message_tlv_types - Optional mapping from message-type values to required
                            TLV-type values. A mapped value of None skips the TLV
                            check for that message type.
    Return Value: True if validation succeeds for every Extender; otherwise False.
    Example: validate_agent_traffic(initialize, capture_paths, message_types)
    """
    try:
        controller_mac = initialize.get_al_mac_address("controller", "cli")
    except Exception as error:
        report_logger.print_error(f"FAIL: Could not read Controller AL MAC: {error}")
        return False
    validation_passed = True
    packets_by_capture = {}
    for extender, capture_path in capture_paths.items():
        if not capture_path:
            report_logger.print_error( f"FAIL: No packet capture is available for {extender}" )
            validation_passed = False
            continue
        try:
            agent_mac = initialize.get_al_mac_address(extender, "cli")
            if capture_path not in packets_by_capture:
                packets_by_capture[capture_path] = reassemble_packets(capture_path)
            packets = packets_by_capture[capture_path]
            if message_tlv_types is None:
                found_message_types = [ message_type for message_type in message_types if any( check_message_presence( packets, message_type, src_mac=source, dst_mac=destination ) for source, destination in ( (controller_mac, agent_mac), (agent_mac, controller_mac) ) ) ]
                if not found_message_types:
                    report_logger.print_error( f"FAIL: No expected Controller/{extender} IEEE 1905 " f"traffic in {capture_path}" )
                    validation_passed = False
                else:
                    for message_type in found_message_types:
                        message_name = get_message_type_name(message_type)
                        report_logger.print_success( f"PASS: Validated IEEE 1905 traffic for {extender}: " f"{message_name} (CMDU 0x{message_type:04X})" )
                continue
            for message_type in message_types:
                message_payloads = []
                for source, destination in ( (controller_mac, agent_mac), (agent_mac, controller_mac) ):
                    message_payloads.extend( check_message_presence( packets, message_type, src_mac=source, dst_mac=destination ) or [] )
                if not message_payloads:
                    report_logger.print_error( f"FAIL: CMDU 0x{message_type:04X} was not captured " f"for {extender}" )
                    validation_passed = False
                    continue
                report_logger.print_success( f"PASS: CMDU 0x{message_type:04X} was captured for {extender}" )
                tlv_type = message_tlv_types.get(message_type)
                if tlv_type is None:
                    continue
                if any( not check_tlv_presence(message_payload, tlv_type) for message_payload in message_payloads ):
                    report_logger.print_error( f"FAIL: TLV 0x{tlv_type:02X} was missing from CMDU " f"0x{message_type:04X} for {extender}" )
                    validation_passed = False
                else:
                    report_logger.print_success( f"PASS: TLV 0x{tlv_type:02X} was present in CMDU " f"0x{message_type:04X} for {extender}" )
        except Exception as error:
            report_logger.print_error( f"FAIL: Could not validate IEEE 1905 traffic for {extender}: {error}" )
            validation_passed = False
            continue
    return validation_passed

def get_configuration_parameter(initialize, device: str, parameter: str):
    """
    Syntax: get_configuration_parameter(initialize, device, parameter)
    Description: Read a supported SSID, radio state, or operating channel from a device.
    Parameters:
        initialize - Testbed initialization and device interface.
        device - Device name to read from.
        parameter - Supported configuration key, such as 'ssid', 'radio_5', or
                    'channel_5'.
    Return Value: The value read from the device.
    Raises: ValueError for unsupported parameters or an empty SSID.
    Example: get_configuration_parameter(initialize, "controller", "channel_5")
    """
    if parameter == "ssid":
        ssid = initialize.get_ssid(device, "2g_ssid_index", "cli")
        if ssid is None or not str(ssid).strip():
            raise ValueError(f"Unable to capture a non-empty SSID for {device}")
        return ssid
    if parameter in RADIO_STATE_PARAMETERS:
        return initialize.get_radio_state(device, parameter, method="cli")
    if parameter in CONFIGURATION_CHANNEL_BANDS:
        band = CONFIGURATION_CHANNEL_BANDS[parameter]
        return initialize.get_operating_channel(device, band)
    raise ValueError(f"Unsupported propagation parameter: {parameter}")

def set_controller_configuration_parameter(initialize, parameter: str, current_value):
    """
    Syntax: set_controller_configuration_parameter(initialize, parameter, current_value)
    Description: Update a supported Controller SSID, radio state, or operating
                 channel. SSIDs and channels are selected randomly from the
                 available GUI options, and radio states are toggled.
    Parameters:
        initialize - Testbed initialization and device interface.
        parameter - Supported configuration key to update.
        current_value - Current setting used to select the target value.
    Return Value: The target value, or None if setting a radio state returns False.
    Raises: ValueError for unsupported parameters or invalid current values.
    Example: set_controller_configuration_parameter(initialize, "channel_5", 42)
    """
    if parameter == "ssid":
        target_value = initialize.get_random_ssid()
        initialize.set_ssid("controller", "mld_iface_index", target_value, "gui")
        return target_value
    if parameter in RADIO_STATE_PARAMETERS:
        if not isinstance(current_value, bool):
            raise ValueError(f"Invalid current radio state: {current_value!r}")
        target_value = not current_value
        band, band_name = RADIO_STATE_PARAMETERS[parameter]
        if not initialize.set_radio_state("controller", band, target_value, method="gui"):
            report_logger.print_error(f"FAIL: GUI {band_name} radio-state update returned false")
            return None
        return target_value
    if parameter in CONFIGURATION_CHANNEL_BANDS:
        if current_value is None:
            report_logger.print_error(f"FAIL: Could not read the current channel for {parameter}")
            return None
        try:
            current_channel = int(current_value)
        except (TypeError, ValueError) as error:
            raise ValueError( f"Invalid current channel for {parameter}: {current_value!r}" ) from error
        band = CONFIGURATION_CHANNEL_BANDS[parameter]
        available_channels = initialize.get_available_channels_for_band("controller", band)
        available_channels = sorted(set(available_channels) - {current_channel})
        if not available_channels:
            raise ValueError(f"No alternate channel is available for {parameter} in the UI")
        target_value = random.choice(available_channels)
        initialize.set_channel_preference_for_band( "controller", band, uncheck_channel=current_channel, check_channel=target_value, priority=14 )
        return target_value
    raise ValueError(f"Unsupported propagation parameter: {parameter}")

def get_configuration_mismatches(initialize, agents: list, parameter: str, expected_value):
    """
    Syntax: get_configuration_mismatches(initialize, agents, parameter, expected_value)
    Description: Check each agent against an expected Controller configuration
                 value and collect mismatch or read-failure details.
    Parameters:
        initialize - Testbed initialization and device interface.
        agents - Iterable of agent device names to check.
        parameter - Configuration key to compare.
        expected_value - Value expected on every agent.
    Return Value: A tuple of (mismatch descriptions, reported values or failure
                   details by agent). Successful SSID checks report the expected
                   SSID value.
    Example: get_configuration_mismatches(initialize, extenders, "channel_5", 42)
    """
    mismatches = []
    observed = {}
    for agent in agents:
        try:
            if parameter == "ssid":
                initialize.check_ssid( agent, "mld_iface_index", str(expected_value), "cli" )
                observed[agent] = expected_value
            else:
                current_value = get_configuration_parameter( initialize, agent, parameter )
                observed[agent] = current_value
                if current_value is None:
                    mismatches.append(f"{agent}: channel read failed")
                    continue
                if str(current_value) != str(expected_value):
                    mismatches.append( f"{agent}: expected={expected_value},observed={current_value}" )
        except Exception as error:
            failure = f"{agent}: read failed: {error}"
            mismatches.append(failure)
            observed.setdefault(agent, failure)
    return mismatches, observed

def wait_for_configuration_propagation( initialize, agents: list, parameter: str, expected_value, timeout=CONFIGURATION_PROPAGATION_TIMEOUT_SEC):
    """
    Syntax: wait_for_configuration_propagation(initialize, agents, parameter, expected_value, timeout=CONFIGURATION_PROPAGATION_TIMEOUT_SEC)
    Description: Poll agents until they report the expected configuration value
                 or the timeout expires.
    Parameters:
        initialize - Testbed initialization and device interface.
        agents - Iterable of agent device names that must receive the value.
        parameter - Configuration key to check.
        expected_value - Value expected on every agent.
        timeout - Maximum wait duration in seconds.
    Return Value: A tuple of (whether propagation succeeded, latest reported
                   values or failure details by agent).
    Example: wait_for_configuration_propagation(initialize, extenders, "ssid", "Mesh")
    """
    deadline = time.monotonic() + timeout
    observed = {}
    while True:
        mismatches, observed = get_configuration_mismatches( initialize, agents, parameter, expected_value )
        if not mismatches:
            return True, observed
        if any(value is None for value in observed.values()):
            return False, observed
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False, observed
        time.sleep(min(CONFIGURATION_POLL_INTERVAL_SEC, remaining))

def wait_for_controller_configuration_update(initialize, parameter: str, expected_value):
    """
    Syntax: wait_for_controller_configuration_update(initialize, parameter, expected_value)
    Description: Poll the Controller until it reports the expected value or the
                 configured timeout expires.
    Parameters:
        initialize - Testbed initialization and device interface.
        parameter - Configuration key to check.
        expected_value - Value expected from the Controller.
    Return Value: A tuple of (whether the update succeeded, the expected SSID
                   after an SSID check or the latest value/failure detail otherwise).
    Example: wait_for_controller_configuration_update(initialize, "channel_5", 58)
    """
    deadline = time.monotonic() + CONFIGURATION_PROPAGATION_TIMEOUT_SEC
    observed = None
    while True:
        if parameter == "ssid":
            try:
                initialize.check_ssid( "controller", "mld_iface_index", str(expected_value), "cli" )
                return True, expected_value
            except Exception as error:
                observed = f"SSID check failed: {error}"
        else:
            try:
                observed = get_configuration_parameter( initialize, "controller", parameter )
            except Exception as error:
                observed = f"Configuration read failed: {error}"
            if observed is None:
                return False, observed
        if str(observed) == str(expected_value):
            return True, observed
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False, observed
        time.sleep(min(CONFIGURATION_POLL_INTERVAL_SEC, remaining))

def restore_controller_configuration_parameter( initialize, parameter: str, original_value ):
    """
    Syntax: restore_controller_configuration_parameter(initialize, parameter, original_value)
    Description: Restore the Controller's SSID, radio state, or operating
                 channel to its original value.
    Parameters:
        initialize - Testbed initialization and device interface.
        parameter - Configuration key to restore.
        original_value - Value to restore.
    Return Value: None. If the current configuration cannot be read, logs an
                  error and returns without attempting restoration.
    Example: restore_controller_configuration_parameter(initialize, "channel_5", 42)
    """
    if parameter == "ssid":
        initialize.set_ssid("controller", "mld_iface_index", original_value, "gui")
        return
    if parameter in RADIO_STATE_PARAMETERS:
        band, band_name = RADIO_STATE_PARAMETERS[parameter]
        if not initialize.set_radio_state("controller", band, bool(original_value), method="gui"):
            report_logger.print_error(f"FAIL: GUI {band_name} radio-state restoration returned false")
        return
    try:
        current_value = get_configuration_parameter( initialize, "controller", parameter )
    except Exception as error:
        report_logger.print_error( f"Unable to read current {parameter} before restoration: {error}" )
        return
    if current_value is None:
        return
    if str(current_value) == str(original_value):
        return
    if parameter in CONFIGURATION_CHANNEL_BANDS:
        band = CONFIGURATION_CHANNEL_BANDS[parameter]
        initialize.set_channel_preference_for_band( "controller", band, uncheck_channel=current_value, check_channel=original_value, priority=14 )

def restore_controller_radio_state(initialize, parameter: str, devices: list) -> bool:
    """
    Syntax: restore_controller_radio_state(initialize, parameter, devices)
    Description: Save and apply the enabled Controller radio profile, then
                 report live radio state separately for the listed devices.
    Parameters:
        initialize - Testbed initialization and device interface.
        parameter - Supported radio-state key, such as 'radio_6'.
        devices - Controller and Extender names whose live states are checked.
    Return Value: True if the GUI saves and applies the profile; otherwise False.
    Example: restore_controller_radio_state(initialize, "radio_6", ["controller"])
    """
    if parameter not in RADIO_STATE_PARAMETERS:
        raise ValueError(f"Unsupported radio-state parameter: {parameter}")
    band, band_name = RADIO_STATE_PARAMETERS[parameter]
    for attempt in range(1, 4):
        try:
            profile_saved = initialize.set_radio_state("controller", band, enable=True, method="gui")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not save and apply the {band_name} radio profile (attempt {attempt}/3): {error}")
            continue
        if not profile_saved:
            report_logger.print_error(f"FAIL: Could not save and apply the {band_name} radio profile (attempt {attempt}/3)")
            continue
        report_logger.print_success(f"PASS: {band_name} radio profile settings were saved and applied through the Controller GUI")
        report_logger.print_info(f"INFO: Waiting 10 seconds before checking live {band_name} radio state; this check is separate from the profile save")
        time.sleep(10)
        for device in devices:
            try:
                device_state = initialize.get_radio_state(device, parameter, method="cli")
                if device_state:
                    report_logger.print_success(f"PASS: Active {band_name} link found on {device}'s configured MLD interface after restoration")
                else:
                    report_logger.print_error(f"FAIL: {band_name} profile was saved, but the live radio remains inactive on {device}")
            except Exception as error:
                report_logger.print_error(f"FAIL: Could not verify restored {band_name} MLD link state on {device}: {error}")
        return True
    report_logger.print_error(f"FAIL: Could not save and apply the enabled {band_name} radio profile through the Controller GUI after 3 attempts")
    return False
