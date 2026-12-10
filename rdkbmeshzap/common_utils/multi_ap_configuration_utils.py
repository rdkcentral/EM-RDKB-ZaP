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

import secrets
import string
import time
from packet_analyzer.packet_dissector import *
from packet_analyzer.message_verify import get_message_type_name
from rdkbmeshzap.common_utils import report_logger

EXPECTED_MLD_LINK_IDS = {0, 1, 2}
PROFILE_NAME = "Home Network"
CONFIGURATION_PARAMETERS = ("ssid", "channel_2_4", "channel_5", "channel_6")
CONFIGURATION_PROPAGATION_TIMEOUT_SEC = 60
CONFIGURATION_POLL_INTERVAL_SEC = 5
CONFIGURATION_CHANNEL_BANDS = { "channel_2_4": ("2.4", (1, 6)), "channel_5": ("5", (42, 58, 106)), "channel_6": ("6", (7, 23, 39)), }
RADIO_STATE_PARAMETERS = { "radio_2_4": ("2g", "2.4 GHz"), "radio_5": ("5g", "5 GHz"), "radio_6": ("6g", "6 GHz"), }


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


def compare_mld_link_ids( initialize, device: str, expected_link_ids: set[int] ) -> tuple[bool, set[int]]:
    """
    Syntax: compare_mld_link_ids(initialize, device, expected_link_ids)
    Description: Read the link IDs reported for a device's mld0 interface and
                 compare them with the expected set.
    Parameters:
        initialize - Testbed initialization and device interface.
        device - Device name, such as 'controller' or 'extender1'.
        expected_link_ids - Set of expected mld0 link IDs.
    Return Value: A tuple of (whether the sets match, the actual link-ID set).
    Example: compare_mld_link_ids(initialize, "controller", {0, 1, 2})
    """
    iw_dev_output = initialize.get_iw_dev_info(device)
    mld_info = initialize.get_iw_interface_details( device, "mld0", iw_dev_output=iw_dev_output )
    actual_link_ids = mld_info["link_ids"]
    return actual_link_ids == expected_link_ids, actual_link_ids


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
    for extender, capture_path in capture_paths.items():
        if not capture_path:
            report_logger.print_error( f"FAIL: No packet capture is available for {extender}" )
            validation_passed = False
            continue
        try:
            agent_mac = initialize.get_al_mac_address(extender, "cli")
            packets = reassemble_packets(capture_path)
            if message_tlv_types is None:
                found_message_types = [ message_type for message_type in message_types if any( check_message_presence( packets, message_type, src_mac=source, dst_mac=destination, ) for source, destination in ( (controller_mac, agent_mac), (agent_mac, controller_mac), ) ) ]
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
                for source, destination in ( (controller_mac, agent_mac), (agent_mac, controller_mac), ):
                    message_payloads.extend( check_message_presence( packets, message_type, src_mac=source, dst_mac=destination, ) or [] )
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


def set_controller_radio_state(initialize, parameter: str, enabled: bool, action: str) -> bool:
    """
    Syntax: set_controller_radio_state(initialize, parameter, enabled, action)
    Description: Set a Controller radio state through the GUI using a supported
                 radio-state parameter.
    Parameters:
        initialize - Testbed initialization and device interface.
        parameter - Radio-state key, such as 'radio_2_4', 'radio_5', or 'radio_6'.
        enabled - True to enable the radio or False to disable it.
        action - Operation name included in failure reporting.
    Return Value: True if the GUI update succeeds; otherwise False.
    Raises: ValueError if parameter is unsupported.
    Example: set_controller_radio_state(initialize, "radio_5", False, "update")
    """
    radio_parameters = RADIO_STATE_PARAMETERS.get(parameter)
    if radio_parameters is None:
        raise ValueError(f"Unsupported radio-state parameter: {parameter}")
    band, band_name = radio_parameters
    if not initialize.set_radio_state( "controller", band, enabled, method="gui" ):
        report_logger.print_error( f"FAIL: GUI {band_name} radio-state {action} returned false" )
        return False
    return True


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
        band = CONFIGURATION_CHANNEL_BANDS[parameter][0]
        return initialize.get_operating_channel(device, band)
    raise ValueError(f"Unsupported propagation parameter: {parameter}")


def set_controller_configuration_parameter(initialize, parameter: str, current_value):
    """
    Syntax: set_controller_configuration_parameter(initialize, parameter, current_value)
    Description: Update a supported Controller SSID, radio state, or operating
                 channel. SSIDs are randomized, radio states are toggled, and
                 channel settings advance through the configured candidates.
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
        if not set_controller_radio_state( initialize, parameter, target_value, "update" ):
            return None
        return target_value
    if parameter in CONFIGURATION_CHANNEL_BANDS:
        try:
            current_channel = int(current_value)
        except (TypeError, ValueError) as error:
            raise ValueError( f"Invalid current channel for {parameter}: {current_value!r}" ) from error
        band, channel_candidates = CONFIGURATION_CHANNEL_BANDS[parameter]
        if current_channel in channel_candidates:
            current_index = channel_candidates.index(current_channel)
            target_value = channel_candidates[ (current_index + 1) % len(channel_candidates) ]
        else:
            target_value = channel_candidates[0]
        initialize.set_channel_preference_for_band( "controller", band, uncheck_channel=current_channel, check_channel=target_value, priority=14, )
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
                current_value = initialize.get_ssid(agent, "mld_iface_index", "cli")
                observed[agent] = current_value
                initialize.check_ssid( agent, "mld_iface_index", str(expected_value), "cli" )
            else:
                current_value = get_configuration_parameter( initialize, agent, parameter )
                observed[agent] = current_value
                if str(current_value) != str(expected_value):
                    mismatches.append( f"{agent}: expected={expected_value},observed={current_value}" )
        except Exception as error:
            failure = f"{agent}: read failed: {error}"
            mismatches.append(failure)
            observed.setdefault(agent, failure)
    return mismatches, observed


def wait_for_configuration_propagation( initialize, agents: list, parameter: str, expected_value, timeout=CONFIGURATION_PROPAGATION_TIMEOUT_SEC, ):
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
        set_controller_radio_state( initialize, parameter, bool(original_value), "restoration" )
        return
    try:
        current_value = get_configuration_parameter( initialize, "controller", parameter )
    except Exception as error:
        report_logger.print_error( f"Unable to read current {parameter} before restoration: {error}" )
        return
    if str(current_value) == str(original_value):
        return
    if parameter in CONFIGURATION_CHANNEL_BANDS:
        band, _ = CONFIGURATION_CHANNEL_BANDS[parameter]
        initialize.set_channel_preference_for_band( "controller", band, uncheck_channel=current_value, check_channel=original_value, priority=14, )
