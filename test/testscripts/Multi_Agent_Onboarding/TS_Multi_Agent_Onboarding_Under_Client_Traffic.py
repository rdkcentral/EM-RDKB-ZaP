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

import random
import time
from rdkbmeshzap.common_utils import report_logger, device_utils, onboarding_utils, traffic_utils

def test_multi_agent_onboarding_under_client_traffic(initialize):
    """
    Verify that onboarding additional Agents does not disturb an already-onboarded Agent that is carrying live client traffic: the client stays associated (no re-association) and traffic is not interrupted.
    """
    report_logger.print_test("Entering test_multi_agent_onboarding_under_client_traffic")
    try:
        initialize.connect_with_device("pdu")
        step_index = 1
        report_logger.print_step(f"Step {step_index}: Get Enabled Extenders and Enabled Clients")
        extenders = device_utils.get_enabled_extenders(initialize)
        report_logger.print_info(f"INFO: Enabled extenders : {extenders}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Choose one random extender from enabled extenders for power off")
        random_extender = random.choice(extenders)
        report_logger.print_info(f"INFO: Random Extender chosen for power off : {random_extender}")
        port = initialize.read_from_database("pdu",f"{random_extender}")
        initialize.pdu_off("pdu", port)
        report_logger.print_info(f"INFO: Power off command sent to Extender {random_extender} on port {port}")
        step_index += 1
        clients = [
             client for client in device_utils.get_enabled_clients(initialize)
             if client.split("_wlan_client")[0] in extenders
             and client.split("_wlan_client")[0] != random_extender
         ]
        if not clients:
             report_logger.print_error("FAIL: No clients are available on another enabled extender")
             return
        report_logger.print_info(f"INFO: Enabled clients : {clients}")
        report_logger.print_step(f"Step {step_index}: Choose one random client from enabled clients for traffic generation")
        random_client = [random.choice(clients)]
        report_logger.print_info(f"INFO: Random Client chosen for traffic generation : {random_client[0]}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Querry Data Element for Device number of entries and Client number of entries")
        Device_Num_Entries = initialize.get_device_number_of_entries("controller","de")
        if Device_Num_Entries is not None:
            report_logger.print_success(f"PASS: Baseline Device number of entries : {Device_Num_Entries}")
        else:
            report_logger.print_error(f"FAIL: Unable to get Device number of entries")
        Client_Num_Entries = initialize.get_dhcpv4_server_pool_clientNumberOfEntries("controller","controller_device_index","de")
        if Client_Num_Entries is not None:
            report_logger.print_success(f"PASS: Baseline Client number of entries : {Client_Num_Entries}")
        else:
            report_logger.print_error(f"FAIL: Unable to get Client number of entries")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Retrive the MAC address of the random client chosen for traffic generation")
        client_mac = initialize.read_from_database( random_client[0],"mac")
        report_logger.print_info(f"INFO: MAC address of the random client chosen for traffic generation : {client_mac}")
        step_index +=1
        report_logger.print_step(f"Step {step_index}: Connect selected clients to EasyMesh SSID and verify association")
        selected_clients = [random_client[0]]
        connected_clients, clients_connected = (traffic_utils.connect_and_verify_clients(initialize, selected_clients))
        if not connected_clients or not clients_connected:
            report_logger.print_error("FAIL: Failed to connect selected clients")
            return
        report_logger.print_info(f"INFO: Successfully connected clients: {connected_clients}")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Starting UDP upstream traffic flow from {random_client[0]} to Controller.")
        server_log = f"controller_upstream_UDP_iperf_server.log"
        client_log = f"controller_upstream_UDP_iperf_client.log"
        server_started = False
        client_ip = initialize.get_wlan_ip_address(f"{random_client[0]}", "cli")
        server_ip = initialize.read_from_database("controller", "bridge_ip")
        server_started = initialize.start_iperf_server("controller", server_ip, server_log)
        server_started = True
        time.sleep(5)
        if server_started:
            report_logger.print_info(f"INFO: Iperf server started successfully on Controller with IP {server_ip}")
            initialize.start_iperf_client(f"{random_client[0]}",server_ip , client_ip,"udp", client_log, 10)
        step_index += 1
        report_logger.print_info(f"INFO: Reading UDP upstream iperf log for {random_client[0]}")
        try:
            log_output = initialize.view_file( random_client[0], client_log)
        except Exception as error:
             report_logger.print_error(f"FAIL: Reading UDP upstream, iperf log failed for {random_client[0]}: {error}")
             return False
        report_logger.print_step(f"Step {step_index}: Power on the previously powered off {random_extender} and wait for it to come online")
        port = initialize.read_from_database("pdu",f"{random_extender}")
        initialize.pdu_on("pdu", port)
        report_logger.print_info(f"INFO: Power on command sent to Extender {random_extender} on port {port}")
        step_index = onboarding_utils.perform_onboarding_and_verify(initialize,onboarding_type="staggered",extenders=[random_extender],step_index=step_index)
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Validate iperf client logs for {random_client[0]} to ensure no packet loss during onboarding of the new Extender")
        traffic_passed =traffic_utils.validate_udp_iperf_output(log_output, f"{random_client[0]}")
        if traffic_passed:
            report_logger.print_success(f"PASS: UDP upstream traffic validation successful for {random_client[0]} with no packet loss during onboarding of the new Extender")
        else:
            report_logger.print_error(f"FAIL: UDP upstream traffic validation failed for {random_client[0]} with packet loss during onboarding of the new Extender")
        step_index += 1
        report_logger.print_step(f"Step {step_index}: Stop iperf server ")
        initialize.stop_iperf_server("controller")
        report_logger.print_info(f"INFO: Iperf server stopped successfully on Controller")
    finally:
        report_logger.print_test("Exiting test_multi_agent_onboarding_under_client_traffic")