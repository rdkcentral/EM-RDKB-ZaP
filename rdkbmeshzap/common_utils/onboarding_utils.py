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

from random import random
import time
from packet_analyzer.packet_dissector import *
from packet_analyzer.message_verify import *
from packet_analyzer.ieee1905_utils import *
from rdkbmeshzap.common_utils import report_logger, device_utils

def perform_onboarding_and_verify(initialize, test_name,
                                  onboarding_type="sequential", extenders=None, step_index=None):
    """
    Syntax: perform_onboarding_and_verify(initialize, test_name, onboarding_type="sequential", extenders=None, step_index=None)
    Description: Perform sequential or staggered onboarding of EasyMesh extenders by controlling their power through the PDU. Verify extender connectivity, validate the updated topology device count on the Controller, and analyze the captured packets to confirm the presence and expected count of EasyMesh messages.
    Parameters: initialize - Testbed interface,
                test_name - Name of the test case, used to identify the packet capture file,
                onboarding_type - Type of onboarding to perform ("sequential" or "staggered"); defaults to "sequential",
                extenders - List of extender device names to be onboarded; used for staggered onboarding,
                step_index - Starting step number for test execution logging; defaults to None.
    Return Value: None. Logs the results of extender onboarding, Controller topology device count verification, and EasyMesh message validation. Reports failures if extender connectivity, topology updates, AL MAC retrieval, or expected message counts are not verified.
    Example: perform_onboarding_and_verify(initialize, "EM_MultiAgentOnboarding_ControllerStability4Agents", onboarding_type="sequential", extenders=["extender1", "extender2", "extender3"], step_index=1)
    """
    capture_name = device_utils.start_capture(initialize, "controller", f"{test_name}.pcap", step_index)
    if step_index is not None:
        step_index += 1
    report_logger.print_step(f"Step {step_index}: Get initial topology device count for controller")
    initial_device_count = initialize.get_device_number_of_entries("controller", "de")
    if onboarding_type == "sequential":
        if initial_device_count is not None:
            report_logger.print_success(f"PASS: Device count for controller retrieved successfully: {initial_device_count}")
        else:
            report_logger.print_error("FAIL: Failed to get device count for controller")            
    else:
        if initial_device_count is not None and initial_device_count < 2:
            report_logger.print_error("FAIL: Initial device count for controller is less than 2, which is unexpected for staggered onboarding")
        else:
            report_logger.print_success(f"PASS: Device count for controller retrieved successfully: {initial_device_count}")
    time.sleep(10)
    if onboarding_type == "sequential":
        extenders = device_utils.get_enabled_extenders(initialize)
    else:
        extenders = [random.choice(extenders)]
    for extender in extenders:
        if onboarding_type == "sequential":
            report_logger.print_info(f"INFO: Enabled extender: {extender}")
            report_logger.print_info(f"INFO: Turning off {extender}")
            initialize.connect_with_device("pdu")
            extender_port = initialize.read_from_database("pdu", f"{extender}")
            report_logger.print_info(f"INFO: Turning off {extender} on port {extender_port}")
            initialize.pdu_off("pdu", extender_port)
            time.sleep(10)
            initialize.close_connection(extender)
    step_index += 1
    for extender in extenders:
        if onboarding_type == "sequential":
            report_logger.print_step(f"Step {step_index}: Sequential onboarding of extenders through PDU")
            extender_port = initialize.read_from_database("pdu", f"{extender}")
            report_logger.print_info(f"INFO: Turning on {extender}")
            initialize.pdu_on("pdu", extender_port)
        else:
            initialize.connect_with_device("pdu")
            time.sleep(5)
            extender_port = initialize.read_from_database("pdu", f"{extender}")
            initialize.pdu_off("pdu", extender_port)
            time.sleep(10)
            initialize.close_connection(extender)
            report_logger.print_step(f"Step {step_index}: Power on the 2nd extender")
            initialize.pdu_on("pdu", extender_port)
        step_index += 1
        connected = False
        report_logger.print_step(f"Step {step_index}: Trying to connect with {extender}")
        for i in range(1, 41):
            report_logger.print_info(f"INFO: FOR loop iteration : {i}")
            report_logger.print_info(f"INFO: Trying to connect with {extender}")
            result = initialize.connect_with_device(extender)
            if result is True:
                report_logger.print_success(f"PASS: Connection SUCCESS with '{extender}'")
                connected = True
                break
            else:
                report_logger.print_error(f"FAIL: Connection FAILED with '{extender}'",log_error=False)
            time.sleep(10)
        if not connected:
            report_logger.print_error(f"FAIL: Unable to connect with '{extender}' after 40 attempts")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Get updated topology device count for controller after onboarding {extender}")
        if onboarding_type == "sequential":
            for i in range(1, 10):
                time.sleep(5)
                updated_device_count_after_onboarding = (initialize.get_device_number_of_entries("controller", "de"))
                if (updated_device_count_after_onboarding is not None
                    and updated_device_count_after_onboarding >= initial_device_count):
                    report_logger.print_success(f"PASS: Updated device count after onboarding {extender} {updated_device_count_after_onboarding}")
                    initial_device_count = updated_device_count_after_onboarding
                    break
                else:
                    report_logger.print_error(f"FAIL: Failed to get updated device count for controller after onboarding {extender}")
        else:
            updated_device_count_after_onboarding = (initialize.get_device_number_of_entries("controller", "de"))
            if (updated_device_count_after_onboarding is not None
                and updated_device_count_after_onboarding >= initial_device_count):
                report_logger.print_success(f"PASS: Updated device count after onboarding 2nd extender: {updated_device_count_after_onboarding}")
            else:
                report_logger.print_error(f"FAIL: Failed to get updated device count for controller after onboarding 2nd extender")
    time.sleep(30)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Stop packet capture on the controller")
    device_utils.stop_and_collect_capture(initialize, "controller", capture_name)
    time.sleep(10)
    step_index += 1
    report_logger.print_step(f"Step {step_index}: Analyze the captured packets to verify the presence of EasyMesh messages and their expected counts")
    pcap_local_dir = initialize.read_from_database("controller", "pcap_local_dir")
    pcap_path = f"{pcap_local_dir}/{capture_name}"
    reassembled = reassemble_packets(pcap_path)
    controller_al_mac = initialize.get_collocated_agent_mac("controller")
    if not controller_al_mac:
        report_logger.print_error("FAIL: Failed to retrieve AL MAC address of the Controller")
        return
    else:
        report_logger.print_info(f"INFO: AL MAC address of the Controller: {controller_al_mac}")
    messages = [MSG_TYPE_AP_AUTOCONFIG_SEARCH,
        MSG_TYPE_AP_AUTOCONFIGURATION_RESPONSE,
        MSG_TYPE_AP_AUTOCONFIGURATION_WSC,
        MSG_TYPE_TOPOLOGY_DISCOVERY,
        MSG_TYPE_AP_TOPOLOGY_QUERY]
    all_messages_valid = True
    minimum_count = 3
    report_logger.print_title("Verifying EasyMesh Message Counts")
    for msg_type in messages:
        message_name = get_message_type_name(msg_type)
        report_logger.print_info(f"INFO: Checking message count: {message_name}")
        payloads = check_message_presence(reassembled, msg_type)
        message_count = len(payloads) if payloads else 0
        if message_count >= minimum_count:
            report_logger.print_success(f"PASS: {message_name} count is  greater than or equal to {minimum_count}. Count: {message_count}")
        else:
            report_logger.print_error(f"FAIL: {message_name} count is {message_count}. Expected count greater than or equal to {minimum_count}")
            all_messages_valid = False
    if all_messages_valid:
        report_logger.print_success("PASS: All EasyMesh message counts are greater than or equal to 3")
    else:
        report_logger.print_error("FAIL: One or more EasyMesh message counts are not greater than or equal to 3")