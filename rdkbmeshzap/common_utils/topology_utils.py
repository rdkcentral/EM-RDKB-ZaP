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

from collections import defaultdict
import re
from typing import Any
from scapy.all import Ether
from packet_analyzer.ieee1905_utils import *
from packet_analyzer.packet_dissector import *
from packet_analyzer.message_verify import *
from rdkbmeshzap.common_utils import device_utils, report_logger

# Match colon-delimited MAC addresses in UI tooltip text.
MAC_PATTERN = re.compile(r"\b[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}\b")
# IEEE 1905 message type for Topology Discovery.
TOPOLOGY_DISCOVERY_TYPE = 0x0000
# Duration of the Topology Discovery packet capture, in seconds.
TIME_DC = 4 * 60
# Maximum allowed interval between successive Topology Discovery messages, in seconds.
MAX_DISCOVERY_INTERVAL = 62
# Maximum allowed response time for a Topology Query.
TOPOLOGY_RESPONSE_TIMEOUT = 1.0
# Wait time for topology traffic to propagate after recovery, in seconds.
TOPOLOGY_PROPAGATION_WAIT_SECONDS = 60
# Timeout for service recovery checks, in seconds.
SERVICE_RECOVERY_TIMEOUT = 60

# TLVs required by Topology Query/Response TLV format validation.
QUERY_PROFILE_TLV = TLV_TYPE_MULTI_AP_PROFILE
RESPONSE_MANDATORY_TLVS = {
    TLV_TYPE_DEVICE_INFORMATION,
    TLV_TYPE_AP_OPERATIONAL_BSS,
    TLV_TYPE_MULTI_AP_PROFILE,
    TLV_TYPE_BSS_CONFIG_REPORT,
    TLV_TYPE_END_OF_MESSAGE,
}
RESPONSE_ZERO_OR_ONE_TLVS = {
    TLV_TYPE_SUPPORTED_SERVICE,
    TLV_TYPE_ASSOCIATED_CLIENTS,
    TLV_TYPE_BACKHAUL_STA_RADIO_CAPABILITIES,
    TLV_TYPE_AGENT_AP_MLD_CONFIGURATION,
    TLV_TYPE_BACKHAUL_STA_MLD_CONFIGURATION,
}
RESPONSE_ZERO_OR_MORE_TLVS = {
    TLV_TYPE_DEVICE_BRIDGING_CAPABILITY,
    TLV_TYPE_NON_1905_NEIGHBOR_DEVICE_LIST,
    TLV_TYPE_1905_NEIGHBOR_DEVICE_LIST,
    TLV_TYPE_ASSOCIATED_STA_MLD_CONFIGURATION,
    TLV_TYPE_TID_TO_LINK_MAPPING_POLICY,
}


def get_em_services(initialize, device, service=None):
    """
    Syntax: get_em_services(initialize, device, service=None)
    Description: Read configured EasyMesh service names for a Controller or Extender.
    Parameters:
        initialize : Testbed interface used to read service names from the database.
        device : Controller or Extender device name.
        service : Optional service key to select a single configured service.
    Return Value: Tuple of service names, or one service name when service is specified.
    Raises: ValueError if the service key or device name is unsupported.
    Example: get_em_services(initialize, "extender1")
    """
    service_parameters = {
        "ieee1905_agent": "ieee1905_agent_service",
        "ieee1905_controller": "ieee1905_controller_service",
        "em_agent": "em_agent_service",
        "em_controller": "em_controller_service",
    }
    if service is not None:
        if service not in service_parameters:
            raise ValueError(f"Unsupported EM service: {service}")
        return initialize.read_from_database("em_services", service_parameters[service])
    elif device == "controller":
        service_keys = (
            "ieee1905_agent_service",
            "ieee1905_controller_service",
            "em_controller_service",
            "em_agent_service",
        )
    elif device == "extender" or re.fullmatch(r"extender\d+", device):
        service_keys = ("ieee1905_agent_service", "em_agent_service")
    else:
        raise ValueError(f"Unsupported EM device: {device}")
    return tuple(
        initialize.read_from_database("em_services", service_key)
        for service_key in service_keys
    )

def collect_interface_details(initialize, devices: list[str]) -> dict[str, dict[str, dict[str, str]]] | None:
    """
    Syntax: collect_interface_details(initialize, devices)
    Description: Read one ``iw dev`` snapshot per device and normalize interfaces.
    Parameters:
        initialize : Testbed interface.
        devices : Controller and Extender device names.
    Return Value: Device-to-interface details mapping, or None if discovery fails.
    Example: collect_interface_details(initialize, ["controller", "extender1"])
    """
    interface_details_by_device = {}
    errors = []
    for device in devices:
        try:
            iw_dev_output = initialize.get_iw_dev_info(device)
            interface_names = device_utils.parse_iw_dev_output(iw_dev_output)
            # Reuse this snapshot for every interface on the device.
            interface_details_by_device[device] = {
                interface: initialize.get_iw_interface_details(device, interface, iw_dev_output=iw_dev_output)
                for interface in interface_names
            }
        except Exception as error:
            errors.append(f"{device}: unable to read wireless interfaces: {error}")
    if errors:
        report_logger.print_error("FAIL: Interface discovery failed: " + "; ".join(errors))
        return None
    return interface_details_by_device

def collect_backhaul_macs(initialize, extenders: list[str], interface_details: dict[str, dict[str, dict[str, str]]]) -> dict[str, str] | None:
    """
    Syntax: collect_backhaul_macs(initialize, extenders, interface_details)
    Description: Map each configured Extender backhaul MAC to its owning Extender.
    Parameters:
        initialize : Testbed interface.
        extenders : Enabled Extender device names.
        interface_details : Normalized wireless interfaces by device.
    Return Value: Backhaul-MAC-to-Extender mapping, or None if discovery fails.
    Example: collect_backhaul_macs(initialize, extenders, interface_details)
    """
    extender_by_backhaul_mac = {}
    errors = []
    for extender in extenders:
        try:
            backhaul_iface = initialize.read_from_database(extender, "backhaul_sta_interface")
        except Exception as error:
            errors.append(f"{extender}: unable to read backhaul_sta_interface: {error}")
            continue
        if not backhaul_iface:
            errors.append(f"{extender}: backhaul_sta_interface is not configured")
            continue
        backhaul_details = interface_details.get(extender, {}).get(backhaul_iface, {})
        link_macs = backhaul_details.get("link_macs", [])
        if isinstance(link_macs, dict):
            link_macs = link_macs.values()
        backhaul_macs = [
            str(mac).strip().lower() for mac in [
                backhaul_details.get("addr", ""),
                *link_macs,
            ] if mac
        ]
        if not backhaul_macs:
            errors.append(f"{extender}: no MAC address found for {backhaul_iface}")
            continue
        # Index by MAC to detect duplicates while preserving Extender ownership.
        duplicate = next((mac for mac in backhaul_macs if mac in extender_by_backhaul_mac), None)
        if duplicate:
            errors.append(f"Duplicate backhaul MAC {duplicate} on {extender} and {extender_by_backhaul_mac[duplicate]}")
            continue
        for backhaul_mac in backhaul_macs:
            extender_by_backhaul_mac[backhaul_mac] = extender
        report_logger.print_info(f"INFO: {extender}: backhaul interface={backhaul_iface}, MACs={backhaul_macs}")
    if errors:
        report_logger.print_error("FAIL: Backhaul MAC discovery failed: " + "; ".join(errors))
        return None
    return extender_by_backhaul_mac

def collect_bridge_station_interfaces(initialize, devices: list[str]) -> dict[str, list[str]] | None:
    """
    Syntax: collect_bridge_station_interfaces(initialize, devices)
    Description: Find wireless station interfaces attached to each device bridge.
    Parameters:
        initialize : Testbed interface.
        devices : Controller and Extender device names.
    Return Value: Device-to-station-interface mapping, or None if discovery fails.
    Example: collect_bridge_station_interfaces(initialize, ["controller", "extender1"])
    """
    station_interfaces_by_device = {}
    errors = []
    for device in devices:
        try:
            bridge_iface = initialize.read_from_database(device, "bridge_iface")
            if not bridge_iface:
                errors.append(f"{device}: bridge_iface is not configured")
                continue
            station_interfaces = initialize.get_bridge_station_interfaces(device, bridge_iface)
        except Exception as error:
            errors.append(f"{device}: unable to read bridge station interfaces: {error}")
            continue
        station_interfaces_by_device[device] = station_interfaces
        interfaces = ", ".join(station_interfaces) or "none"
        report_logger.print_info(f"INFO: {device} bridge station interfaces: {interfaces}")
    if errors:
        report_logger.print_error("FAIL: Bridge interface discovery failed: " + "; ".join(errors))
        return None
    return station_interfaces_by_device

def collect_station_macs(initialize, station_interfaces_by_device: dict[str, list[str]]) -> dict[str, set[str]] | None:
    """
    Syntax: collect_station_macs(initialize, station_interfaces_by_device)
    Description: Read associated station MAC addresses from each bridge station interface.
    Parameters:
        initialize : Testbed interface.
        station_interfaces_by_device : Device-to-station-interface mapping.
    Return Value: Device-to-set-of-associated-station-MACs mapping, or None if discovery fails.
    Example: collect_station_macs(initialize, station_interfaces_by_device)
    """
    station_macs_by_device = {}
    errors = []
    for device, station_interfaces in station_interfaces_by_device.items():
        station_macs_by_device[device] = set()
        if not station_interfaces:
            report_logger.print_info(f"INFO: {device} bridge station table has no interfaces to read")
            continue
        # Merge station records from all bridge interfaces on this device.
        for station_iface in station_interfaces:
            try:
                station_macs = {
                    str(mac).lower()
                    for mac in initialize.get_iw_station_details(device, station_iface, "macs")
                }
            except Exception as error:
                errors.append(f"{device}: unable to read station MACs on {station_iface}: {error}")
                continue
            station_macs_by_device[device].update(station_macs)
            associated_macs = ", ".join(sorted(station_macs)) or "none"
            report_logger.print_info(f"INFO: {device} bridge station table on {station_iface} contains MACs: {associated_macs}")
    if errors:
        report_logger.print_error("FAIL: Station MAC discovery failed: " + "; ".join(errors))
        return None
    return station_macs_by_device

def validate_backhaul_associations(extenders: list[str], parent_by_agent: dict[str, str], extender_by_backhaul_mac: dict[str, str], station_macs_by_device: dict[str, set[str]]) -> bool:
    """
    Syntax: validate_backhaul_associations(extenders, parent_by_agent, extender_by_backhaul_mac, station_macs_by_device)
    Description: Verify each Extender's backhaul MAC appears in its mapped parent's station table.
    Parameters:
        extenders : Enabled Extender device names.
        parent_by_agent : Mapping from Extender names to their parent device names.
        extender_by_backhaul_mac : Mapping from backhaul MAC addresses to Extender names.
        station_macs_by_device : Device-to-set-of-associated-station-MACs mapping.
    Return Value: True when all backhaul associations are present; otherwise False.
    Example: validate_backhaul_associations(extenders, parent_by_agent, extender_by_backhaul_mac, station_macs_by_device)
    """
    errors = []
    backhaul_macs_by_extender = {}
    for mac, extender in extender_by_backhaul_mac.items():
        backhaul_macs_by_extender.setdefault(extender, set()).add(mac)
    for extender in extenders:
        parent = parent_by_agent[extender]
        matching_macs = backhaul_macs_by_extender.get(extender, set()).intersection(station_macs_by_device.get(parent, set()))
        if not matching_macs:
            errors.append(f"{extender}: none of its backhaul MACs were found in {parent}'s bridge station table")
            continue
        report_logger.print_info(f"INFO: {extender} backhaul MAC {sorted(matching_macs)[0]} appears in {parent}'s station table")
    if errors:
        report_logger.print_error("FAIL: Backhaul association validation failed: " + "; ".join(errors))
        return False
    return True

def validate_parent_chains(parent_by_agent: dict[str, str]) -> bool:
    """
    Syntax: validate_parent_chains(parent_by_agent)
    Description: Ensure each Extender's parent chain reaches the Controller without cycles.
    Parameters:
        parent_by_agent : Mapping from Extender names to their parent device names.
    Return Value: True when every chain reaches the Controller; otherwise False.
    Example: validate_parent_chains({"extender1": "controller"})
    """
    errors = []
    for extender in parent_by_agent:
        current = extender
        # A repeated device in this path means the parent links contain a loop.
        visited = set()
        chain_valid = True
        while current != "controller":
            if current in visited:
                errors.append(f"Topology loop detected while tracing {extender}")
                chain_valid = False
                break
            visited.add(current)
            parent = parent_by_agent.get(current)
            if parent is None:
                errors.append(f"{extender}: parent chain ends at {current}, not controller")
                chain_valid = False
                break
            current = parent
        if chain_valid:
            report_logger.print_info(f"INFO: {extender}'s parent chain reaches the Controller without loops")
    if errors:
        report_logger.print_error("FAIL: Parent-chain validation failed: " + "; ".join(errors))
        return False
    return True

def classify_topology(devices: list[str], extender_to_parent_map: dict[str, str]) -> str | None:
    """
    Syntax: classify_topology(devices, extender_to_parent_map)
    Description: Classify a validated parent graph as star, daisy-chain, or hybrid.
    Parameters:
        devices : Controller and Extender device names.
        extender_to_parent_map : Mapping of each Extender to its parent device.
    Return Value: Topology type, or None when the parent graph is not a supported shape.
    Example: classify_topology(devices, extender_to_parent_map)
    """
    children = {device: set() for device in devices}
    for extender, parent in extender_to_parent_map.items():
        children[parent].add(extender)
    # Separate flat stars and single chains from topologies with mixed branching.
    if all(parent == "controller" for parent in extender_to_parent_map.values()):
        topology_type = "star"
    elif len(children["controller"]) == 1 and all(
        len(device_children) <= 1 for device_children in children.values()
    ):
        topology_type = "daisy"
    else:
        has_star_component = any(len(device_children) > 1 for device_children in children.values())
        has_daisy_component = any(parent != "controller" for parent in extender_to_parent_map.values())
        topology_type = "hybrid" if has_star_component and has_daisy_component else None
    if topology_type is None:
        report_logger.print_error("FAIL: Invalid topology: parent relationships do not form a star, daisy-chain, or hybrid (star + daisy-chain) topology")
        return None
    return topology_type

def read_ui_topology_graph(page) -> dict[str, Any]:
    """
    Syntax: read_ui_topology_graph(page)
    Description: Read unique node IDs, display labels, the root, and links from the rendered graph.
        Each ID is the node's SVG child index for this graph snapshot; labels may repeat.
    Parameters:
        page : Controller Network Topology page.
    Return Value: Mapping containing the root ID, nodes as ``{id, label}``, and edges as ID pairs.
    Example: read_ui_topology_graph(page)
    """
    page.wait_for_function(
        """() => {
            const nodes = document.querySelectorAll("svg .nodes > *");
            return nodes.length > 0 && Array.from(nodes).every(node =>
                Array.from(node.querySelectorAll("text"))
                    .some(label => (label.textContent || "").trim()) &&
                node.transform.baseVal.consolidate()
            );
        }""",
        timeout=15000,
    )
    return page.evaluate(
        """() => {
            const nodeGroup = document.querySelector("svg .nodes");
            const svg = nodeGroup?.ownerSVGElement;
            if (!svg) {
                return { error: "Network Topology SVG was not found", nodes: [], edges: [] };
            }
            // Use each SVG child's index as a unique ID, even when labels repeat.
            const nodes = Array.from(nodeGroup.children, (node, id) => {
                const labels = Array.from(node.querySelectorAll("text"))
                    .map(label => (label.textContent || "").trim())
                    .filter(Boolean);
                const transform = node.transform.baseVal.consolidate();
                return labels.length && transform ? {
                    id,
                    label: labels[labels.length - 1],
                    x: transform.matrix.e,
                    y: transform.matrix.f,
                    isRoot: node.querySelectorAll("circle").length === 0
                } : null;
            }).filter(Boolean);
            const roots = nodes.filter(node => node.isRoot);

            // Resolve edge endpoints to node IDs so duplicate labels stay distinct.
            const nearestNode = point => nodes.reduce((closest, candidate) => {
                const distance = Math.hypot(candidate.x - point.x, candidate.y - point.y);
                return !closest || distance < closest.distance
                    ? { id: candidate.id, distance }
                    : closest;
            }, null)?.id ?? null;
            const edges = Array.from(svg.querySelectorAll(".edges > path"), path => {
                const length = path.getTotalLength();
                return length ? {
                    source: nearestNode(path.getPointAtLength(0)),
                    target: nearestNode(path.getPointAtLength(length))
                } : null;
            }).filter(Boolean);
            return {
                root: roots.length === 1 ? roots[0].id : null,
                nodes: nodes.map(({ id, label }) => ({ id, label })),
                edges
            };
        }"""
    )

def map_ui_nodes_to_devices(page, ui_nodes, devices, interface_details, root_id):
    """
    Syntax: map_ui_nodes_to_devices(page, ui_nodes, devices, interface_details, root_id)
    Description: Map UI node IDs to devices using live interface MACs from ``iw dev``.
    Parameters:
        page : Controller Network Topology page.
        ui_nodes : Rendered topology nodes with SVG child-index ``id`` values and display ``label`` values.
        devices : Controller and Extender device names.
        interface_details : Normalized wireless interfaces by device.
        root_id : SVG child-index ID of the root node, matching the IDs in ``ui_nodes``.
    Return Value: Device-to-node-ID mapping and any mapping errors; labels are for diagnostics only.
    Example: map_ui_nodes_to_devices(page, ui_nodes, devices, interface_details, root_id)
    """
    node_locator = page.locator("svg .nodes").first.locator(":scope > *")
    tooltip_locator = page.locator("#custom-tooltip")
    device_radio_macs = {
        device: {
            str(mac).strip().lower()
            for interface in interface_details.get(device, {}).values()
            for mac in (
                [interface.get("addr", "")]
                + list(
                    interface.get("link_macs", {}).values()
                    if isinstance(interface.get("link_macs", {}), dict)
                    else interface.get("link_macs", [])
                )
            )
            if mac
        }
        for device in devices
    }
    # Key device mappings by node ID; use labels only in diagnostics.
    device_to_ui_node = {}
    node_labels = {node["id"]: node["label"] for node in ui_nodes}
    errors = []
    for node in ui_nodes:
        node_id = node["id"]
        label = node["label"]
        try:
            # The ID is the SVG child index, so it selects the matching rendered node.
            node_locator.nth(node_id).hover()
            tooltip_locator.wait_for(state="visible", timeout=5000)
            tooltip_text = tooltip_locator.inner_text(timeout=5000)
        except Exception as error:
            if node_id != root_id:
                errors.append(f"Could not inspect UI node {label}: {error}")
            continue
        displayed_radio_macs = {
            match.group(0).lower()
            for match in MAC_PATTERN.finditer(tooltip_text)
        }
        matching_devices = [
            device
            for device, radio_macs in device_radio_macs.items()
            if displayed_radio_macs & radio_macs
        ]
        if not matching_devices and node_id == root_id:
            continue
        if len(matching_devices) != 1:
            errors.append(f"UI node {label} maps to {len(matching_devices)} configured devices by its displayed radio MACs {sorted(displayed_radio_macs)}")
            continue
        device = matching_devices[0]
        if device in device_to_ui_node:
            previous_node_id = device_to_ui_node[device]
            errors.append(f"Configured device {device} appears under multiple UI nodes: {previous_node_id} ({node_labels[previous_node_id]}) and {node_id} ({label})")
            continue
        device_to_ui_node[device] = node_id
        report_logger.print_info(f"INFO: UI node {label} maps to {device}")
    return device_to_ui_node, errors

def extract_topology_discovery_packet_details(capture_path):
    """
    Syntax: extract_topology_discovery_packet_details(capture_path)
    Description: Reassemble a capture and extract details from Topology Discovery packets.
    Parameters:
        capture_path : Path to the captured packet file.
    Return Value: Discovery packet details sorted by timestamp.
    Raises: ValueError if a Topology Discovery packet has a missing or invalid AL MAC Address TLV.
    Example: extract_topology_discovery_packet_details("capture.pcap")
    """
    details = []
    for index, packet in enumerate(reassemble_packets(capture_path)):
        payloads = check_message_presence([packet], TOPOLOGY_DISCOVERY_TYPE)
        if not payloads:
            continue
        payload = payloads[0]
        tlvs = check_tlv_presence(payload, TLV_TYPE_AL_MAC_ADDRESS)
        if not tlvs:
            raise ValueError(f"Discovery packet {index} is missing the AL MAC Address TLV")
        if len(tlvs) != 1:
            raise ValueError(f"Discovery packet {index} must contain exactly one AL MAC Address TLV; found {len(tlvs)}")
        tlv_length = int.from_bytes(tlvs[0][1:3], "big")
        if tlv_length != 6:
            raise ValueError(f"Discovery packet {index} AL MAC Address TLV length must be 6; found {tlv_length}")
        eth = packet[Ether]
        details.append({
            "timestamp": packet.time,
            "src_mac": eth.src.lower(),
            "al_mac": ":".join(f"{byte:02x}" for byte in tlvs[0][3:]),
            "dst_mac": eth.dst.lower(),
            "msg_id": int.from_bytes(payload[4:6], "big"),
            "payload": payload,
            "packet_index": index,
        })
    return sorted(details, key=lambda packet: packet["timestamp"])

def validate_topology_discovery_packets(discovery_details, expected_devices):
    """
    Syntax: validate_topology_discovery_packets(discovery_details, expected_devices)
    Description: Validate Topology Discovery packet counts, intervals, and capture coverage for each expected device.
    Parameters:
        discovery_details : Extracted Topology Discovery packet records with AL MACs and timestamps.
        expected_devices : Mapping of device names to their expected AL MAC addresses.
    Return Value: False if expected_devices is empty; otherwise None. Validation results are logged.
    Example: validate_topology_discovery_packets(details, {"controller": "00:11:22:33:44:55"})
    """
    if not expected_devices:
        report_logger.print_error("FAIL: No enabled devices available for discovery validation")
        return False
    minimum_packet_count = max(2, TIME_DC // MAX_DISCOVERY_INTERVAL)
    expected_macs = {al_mac.lower() for al_mac in expected_devices.values()}
    packets_by_mac = defaultdict(list)
    for packet in discovery_details:
        al_mac = packet["al_mac"].lower()
        if al_mac in expected_macs:
            packets_by_mac[al_mac].append(packet["timestamp"])
    for device, al_mac in expected_devices.items():
        timestamps = sorted(packets_by_mac[al_mac.lower()])
        report_logger.print_info(f"INFO: {device}: {len(timestamps)} discovery packets")
        if not timestamps:
            report_logger.print_error(f"FAIL: {device} (AL MAC {al_mac}) sent no discovery packets")
            continue
        if len(timestamps) < minimum_packet_count:
            report_logger.print_error(f"FAIL: {device} (AL MAC {al_mac}) sent fewer than {minimum_packet_count} Topology Discovery packets for the {TIME_DC}s observation period")
            continue
        intervals = [later - earlier for earlier, later in zip(timestamps, timestamps[1:])]
        invalid_intervals = [interval for interval in intervals if not 0 < interval <= MAX_DISCOVERY_INTERVAL]
        if invalid_intervals:
            report_logger.print_error( f"FAIL: {device} (AL MAC {al_mac}) has invalid discovery intervals: " f"{', '.join(f'{interval:.3f}s' for interval in invalid_intervals)} " f"(limit: {MAX_DISCOVERY_INTERVAL}s)" )
            continue
        observed_span = timestamps[-1] - timestamps[0]
        minimum_observed_span = TIME_DC - (2 * MAX_DISCOVERY_INTERVAL)
        if observed_span < minimum_observed_span:
            report_logger.print_error( f"FAIL: {device} (AL MAC {al_mac}) discovery packets cover only " f"{observed_span:.3f}s of the {TIME_DC}s observation period " f"(minimum: {minimum_observed_span}s)" )
            continue
        report_logger.print_success(f"PASS: {device} sent Topology Discovery packets with all intervals at or below {MAX_DISCOVERY_INTERVAL}s")


def extract_topology_query_response_details(capture_path):
    """
    Syntax: extract_topology_query_response_details(capture_path)
    Description: Extract reassembled Topology Query and Response packet records from a capture.
    Parameters:
        capture_path : Path to the PCAP file.
    Return Value: Query and Response packet details sorted by timestamp.
    Example: extract_topology_query_response_details("topology.pcap")
    """
    details = []
    for index, packet in enumerate(reassemble_packets(capture_path)):
        # Extract only Topology Query and Response CMDUs from the capture.
        payload = bytes(packet.payload)
        if len(payload) < 8:
            continue
        message_type = int.from_bytes(payload[2:4], "big")
        if message_type not in (MSG_TYPE_AP_TOPOLOGY_QUERY, MSG_TYPE_AP_TOPOLOGY_RESPONSE):
            continue
        eth = packet[Ether]
        details.append({
            "timestamp": float(packet.time),
            "message_type": message_type,
            "msg_id": int.from_bytes(payload[4:6], "big"),
            "src_mac": eth.src.lower(),
            "dst_mac": eth.dst.lower(),
            "packet_index": index,
        })
    return sorted(details, key=lambda packet: packet["timestamp"])

def get_first_topology_discovery_boundary(discovery_details, responder_al_mac, recovery_boundary=None):
    """
    Syntax: get_first_topology_discovery_boundary(discovery_details, responder_al_mac, recovery_boundary=None)
    Description: Find the first Topology Discovery timestamp for a responder after an optional recovery boundary.
    Parameters:
        discovery_details : Extracted Topology Discovery packet details.
        responder_al_mac : Responder AL MAC address.
        recovery_boundary : Optional minimum discovery timestamp.
    Return Value: First eligible discovery timestamp, or None when no matching packet exists.
    Example: get_first_topology_discovery_boundary(discovery_details, extender_al_mac, recovery_started_at)
    """
    responder_al_mac = responder_al_mac.lower()
    timestamps = [
        discovery["timestamp"]
        for discovery in discovery_details
        if discovery["al_mac"].lower() == responder_al_mac
        and (recovery_boundary is None or discovery["timestamp"] >= recovery_boundary)
    ]
    return min(timestamps) if timestamps else None

def validate_topology_response_1905_neighbor_device_tlvs(capture_path, step, discovery_details=None, recovery_boundary=None, responder_al_mac=None):
    """
    Syntax: validate_topology_response_1905_neighbor_device_tlvs(capture_path, step, discovery_details=None, recovery_boundary=None, responder_al_mac=None)
    Description: Validate Neighbor Device TLVs in Topology Responses after the responder's first eligible Topology Discovery.
    Parameters:
        capture_path : Path to the PCAP file.
        step : Report step number.
        discovery_details : Optional extracted Topology Discovery packet details.
        recovery_boundary : Optional minimum discovery timestamp after recovery.
        responder_al_mac : Optional responder AL MAC used to select the Discovery boundary.
    Return Value: True when all eligible Responses contain valid Neighbor Device TLVs; otherwise False.
    Example: validate_topology_response_1905_neighbor_device_tlvs("topology.pcap", 1, discovery_details, recovery_started_at, extender_al_mac)
    """
    boundary = None
    if discovery_details is not None and responder_al_mac is not None:
        boundary = get_first_topology_discovery_boundary(discovery_details, responder_al_mac, recovery_boundary)
        if boundary is None:
            report_logger.print_error(f"FAIL: No eligible Topology Discovery was received from {responder_al_mac}")
            return False
    # Validate each Topology Response independently so one malformed packet is reported clearly.
    validation_results = []
    response_number = 0
    for packet in reassemble_packets(capture_path):
        if not packet.haslayer(Ether):
            continue
        payload = bytes(packet[Ether].payload)
        if len(payload) < 8 or int.from_bytes(payload[2:4], "big") != MSG_TYPE_AP_TOPOLOGY_RESPONSE:
            continue
        if boundary is not None and packet.time < boundary:
            continue
        response_number += 1
        message_id = int.from_bytes(payload[4:6], "big")
        found, _lengths, values, _eom, error = parse_tlvs(payload)
        report_logger.print_step(f"STEP {step}.{response_number}: Validate 1905 Neighbor Device TLV in Topology Response MID {message_id}")
        if error or found is None or values is None:
            report_logger.print_error(f"FAIL: Topology Response MID {message_id} contains malformed or truncated TLV data")
            validation_results.append(False)
            continue
        # Keep only 1905 Neighbor Device TLVs; other Response TLVs are outside this helper's scope.
        neighbor_tlvs = [value for tlv_type, value in zip(found, values) if tlv_type == TLV_TYPE_1905_NEIGHBOR_DEVICE_LIST]
        valid_tlvs = not error and bool(neighbor_tlvs)
        for value in neighbor_tlvs:
            if len(value) < 6 or (len(value) - 6) % 7:
                valid_tlvs = False
                break
        if valid_tlvs:
            report_logger.print_success(f"PASS: Topology Response MID {message_id} contains {len(neighbor_tlvs)} valid 1905 Neighbor Device TLV(s)")
        elif error:
            report_logger.print_error(f"FAIL: Topology Response MID {message_id} contains malformed TLV data")
        elif not neighbor_tlvs:
            report_logger.print_error(f"FAIL: Topology Response MID {message_id} contains no 1905 Neighbor Device TLV")
        else:
            report_logger.print_error(f"FAIL: Topology Response MID {message_id} contains an invalid 1905 Neighbor Device TLV")
        validation_results.append(valid_tlvs)
    if not validation_results:
        report_logger.print_step(f"STEP {step}.1: Validate 1905 Neighbor Device TLVs in Topology Responses")
        report_logger.print_error("FAIL: Captured packets contain no Topology Response messages")
        return False
    return all(validation_results)

def extract_topology_response_1905_neighbor_macs(capture_path, start_time=None):
    """
    Syntax: extract_topology_response_1905_neighbor_macs(capture_path, start_time=None)
    Description: Extract neighbor AL MAC sets from valid 1905 Neighbor Device TLVs.
    Parameters:
        capture_path : Path to the PCAP file.
        start_time : Optional packet timestamp boundary.
    Return Value: List of Response records containing responder MAC, MID, and neighbor AL MAC set.
    Example: extract_topology_response_1905_neighbor_macs("topology.pcap")
    """
    neighbor_mac_sets = []
    for packet in reassemble_packets(capture_path):
        if not packet.haslayer(Ether):
            continue
        if start_time is not None and packet.time < start_time:
            continue
        payload = bytes(packet[Ether].payload)
        if len(payload) < 8 or int.from_bytes(payload[2:4], "big") != MSG_TYPE_AP_TOPOLOGY_RESPONSE:
            continue
        found, _lengths, values, _eom, error = parse_tlvs(payload)
        if error:
            continue
        neighbor_tlv_values = [
            value for tlv_type, value in zip(found, values)
            if tlv_type == TLV_TYPE_1905_NEIGHBOR_DEVICE_LIST
        ]
        if not neighbor_tlv_values or any(len(value) < 6 or (len(value) - 6) % 7 for value in neighbor_tlv_values):
            continue
        neighbor_macs = set()
        for value in neighbor_tlv_values:
            neighbor_macs.update(
                ":".join(f"{byte:02x}" for byte in value[offset:offset + 6])
                for offset in range(6, len(value), 7)
            )
        neighbor_mac_sets.append({
            "responder_mac": packet[Ether].src.lower(),
            "destination_mac": packet[Ether].dst.lower(),
            "message_id": int.from_bytes(payload[4:6], "big"),
            "neighbor_macs": neighbor_macs,
        })
    return neighbor_mac_sets

def filter_topology_packets_by_device_pair(query_response_details, controller_al_mac, extender_al_mac):
    """
    Syntax: filter_topology_packets_by_device_pair(query_response_details, controller_al_mac, extender_al_mac)
    Description: Filter captured packets exchanged between one Controller and Extender pair.
    Parameters:
        query_response_details : Extracted packet details.
        controller_al_mac : Controller AL MAC address.
        extender_al_mac : Extender AL MAC address.
    Return Value: Packet details exchanged by the specified device pair.
    Example: filter_topology_packets_by_device_pair(details, controller_mac, extender_mac)
    """
    return [
        packet for packet in query_response_details
        if {packet["src_mac"], packet["dst_mac"]}
        == {controller_al_mac, extender_al_mac}
    ]

def validate_topology_query_tlvs(capture_path, boundaries=None):
    """
    Syntax: validate_topology_query_tlvs(capture_path, boundaries=None)
    Description: Validate the format and values of Topology Query TLVs.
    Parameters:
        capture_path : Path to the PCAP file.
        boundaries : Optional per-device capture start timestamps; defaults to no boundary filtering.
    Return Value: True when all eligible Query TLVs are valid; otherwise False.
    Example: validate_topology_query_tlvs("topology.pcap")
    """
    if boundaries is None:
        boundaries = {}
    validation_passed = True
    validated_packet_count = 0
    for packet in reassemble_packets(capture_path):
        if not packet.haslayer(Ether):
            continue
        payload = bytes(packet[Ether].payload)
        if len(payload) < 8 or int.from_bytes(payload[2:4], "big") != MSG_TYPE_AP_TOPOLOGY_QUERY:
            continue
        if packet.time < boundaries.get(packet[Ether].src.lower(), float("-inf")):
            continue
        if packet.time < boundaries.get(packet[Ether].dst.lower(), float("-inf")):
            continue
        validated_packet_count += 1
        found, lengths, values, eom, error = parse_tlvs(payload)
        message_id = int.from_bytes(payload[4:6], "big")
        exchange = f"{packet[Ether].src.lower()} -> {packet[Ether].dst.lower()}"
        report_logger.print_title(f"Validating Topology Query MID {message_id} ({exchange})")
        if error or found is None or lengths is None or values is None:
            report_logger.print_error(f"FAIL: Query MID {message_id} contains malformed or truncated TLV data")
            validation_passed = False
            continue
        structure_valid = not error and bool(found) and eom and found[-1] == TLV_TYPE_END_OF_MESSAGE
        length_valid = bool(lengths) and lengths[-1] == 0 and not any(length < 0 for length in lengths)
        profile_count_valid = found.count(QUERY_PROFILE_TLV) == 1
        allowed_tlvs_valid = all(tlv in {QUERY_PROFILE_TLV, TLV_TYPE_END_OF_MESSAGE} for tlv in found)
        profile_index = found.index(QUERY_PROFILE_TLV) if QUERY_PROFILE_TLV in found else -1
        profile_length_valid = profile_index >= 0 and lengths[profile_index] == 1
        profile_value_valid = profile_index >= 0 and len(values[profile_index]) == 1 and values[profile_index][0] in {0x01, 0x02, 0x03}
        if profile_count_valid and profile_length_valid and profile_value_valid:
            report_logger.print_success(f"PASS: Query MID {message_id} Multi-AP Profile TLV (0xB3) is present once, has length 1, and contains a valid profile value")
        else:
            failed_profile_checks = []
            if not profile_count_valid:
                failed_profile_checks.append("count")
            if not profile_length_valid:
                failed_profile_checks.append("length")
            if not profile_value_valid:
                failed_profile_checks.append("value")
            report_logger.print_error(f"FAIL: Query MID {message_id} Multi-AP Profile TLV (0xB3) validation failed: {', '.join(failed_profile_checks)}")
        if structure_valid and length_valid:
            report_logger.print_success(f"PASS: Query MID {message_id} End of Message TLV (0x00) is present with valid structure and length")
        else:
            report_logger.print_error(f"FAIL: Query MID {message_id} End of Message TLV (0x00) structure or length is invalid")
        if allowed_tlvs_valid:
            report_logger.print_success(f"PASS: Query MID {message_id} All Query TLVs are allowed")
        else:
            report_logger.print_error(f"FAIL: Query MID {message_id} Query contains an unexpected TLV")
        valid = all((structure_valid, length_valid, profile_count_valid, allowed_tlvs_valid, profile_length_valid, profile_value_valid))
        validation_passed = validation_passed and valid
    if not validated_packet_count:
        report_logger.print_error("FAIL: No post-recovery Topology Query packets were available for TLV validation")
        return False
    return validation_passed

def validate_topology_response_tlvs(capture_path, boundaries=None):
    """
    Syntax: validate_topology_response_tlvs(capture_path, boundaries=None)
    Description: Validate the format, cardinality, and fields of Response TLVs.
    Parameters:
        capture_path : Path to the PCAP file.
        boundaries : Optional per-device capture start timestamps; defaults to no boundary filtering.
    Return Value: True when all eligible Response TLVs are valid; otherwise False.
    Example: validate_topology_response_tlvs("topology.pcap")
    """
    if boundaries is None:
        boundaries = {}
    validation_passed = True
    validated_packet_count = 0
    for packet in reassemble_packets(capture_path):
        if not packet.haslayer(Ether):
            continue
        payload = bytes(packet[Ether].payload)
        if len(payload) < 8 or int.from_bytes(payload[2:4], "big") != MSG_TYPE_AP_TOPOLOGY_RESPONSE:
            continue
        if packet.time < boundaries.get(packet[Ether].src.lower(), float("-inf")):
            continue
        if packet.time < boundaries.get(packet[Ether].dst.lower(), float("-inf")):
            continue
        validated_packet_count += 1
        found, lengths, values, eom, error = parse_tlvs(payload)
        message_id = int.from_bytes(payload[4:6], "big")
        exchange = f"{packet[Ether].src.lower()} -> {packet[Ether].dst.lower()}"
        report_logger.print_title(f"Validating Topology Response MID {message_id} ({exchange})")
        if error or found is None or lengths is None or values is None:
            report_logger.print_error(f"FAIL: Response MID {message_id} contains malformed or truncated TLV data")
            validation_passed = False
            continue
        structure_valid = not error and bool(found) and eom and found[-1] == TLV_TYPE_END_OF_MESSAGE
        length_valid = bool(lengths) and lengths[-1] == 0 and not any(length < 0 for length in lengths)
        counts = {tlv: found.count(tlv) for tlv in set(found)}
        allowed = RESPONSE_MANDATORY_TLVS | RESPONSE_ZERO_OR_ONE_TLVS | RESPONSE_ZERO_OR_MORE_TLVS | {TLV_TYPE_END_OF_MESSAGE}
        mandatory_presence_valid = RESPONSE_MANDATORY_TLVS.issubset(counts)
        mandatory_count_valid = all(counts.get(tlv, 0) == 1 for tlv in RESPONSE_MANDATORY_TLVS)
        optional_count_valid = all(counts.get(tlv, 0) <= 1 for tlv in RESPONSE_ZERO_OR_ONE_TLVS)
        allowed_tlvs_valid = all(tlv in allowed for tlv in found)
        known_tlvs = [
            # Exclude unknown TLVs from field checks; report them through allowed-TLV validation.
            (tlv_type, length, value)
            for tlv_type, length, value in zip(found, lengths, values)
            if tlv_type in allowed
        ]
        invalid_field_tlvs = [
            tlv_type
            for tlv_type, length, value in known_tlvs
            if not validate_topology_response_tlv_format(tlv_type, value, length)
        ]
        field_validation_valid = not invalid_field_tlvs
        unexpected_tlvs = sorted({tlv for tlv in found if tlv not in allowed})
        if length_valid:
            report_logger.print_success(f"PASS: Response MID {message_id} All TLVs have valid lengths")
        else:
            report_logger.print_error(f"FAIL: Response MID {message_id} One or more TLVs have invalid lengths")
        mandatory_names = ", ".join(get_tlv_type_name(tlv) for tlv in sorted(RESPONSE_MANDATORY_TLVS - {TLV_TYPE_END_OF_MESSAGE}))
        if mandatory_presence_valid and mandatory_count_valid:
            report_logger.print_success(f"PASS: Response MID {message_id} Mandatory Response TLVs are present and each occurs exactly once: {mandatory_names}")
        else:
            failed_mandatory_checks = []
            if not mandatory_presence_valid:
                failed_mandatory_checks.append("missing TLV")
            if not mandatory_count_valid:
                failed_mandatory_checks.append("invalid count")
            report_logger.print_error(f"FAIL: Response MID {message_id} Mandatory Response TLV validation failed ({', '.join(failed_mandatory_checks)}): {mandatory_names}")
        if optional_count_valid:
            optional_names = ", ".join(get_tlv_type_name(tlv) for tlv in sorted(RESPONSE_ZERO_OR_ONE_TLVS))
            report_logger.print_success(f"PASS: Response MID {message_id} Optional Response TLVs may occur zero or one time: {optional_names}")
        else:
            report_logger.print_error(f"FAIL: Response MID {message_id} Optional Response TLV occurs more than once")
        if allowed_tlvs_valid:
            report_logger.print_success(f"PASS: Response MID {message_id} All Response TLVs are allowed")
        else:
            unexpected_names = ", ".join(f"{get_tlv_type_name(tlv)} (0x{tlv:02X})" for tlv in unexpected_tlvs)
            report_logger.print_error(f"FAIL: Response MID {message_id} Response contains unexpected TLV(s): {unexpected_names}")
        if field_validation_valid:
            report_logger.print_success(f"PASS: Response MID {message_id} Recognized Response TLV fields have valid values")
        else:
            invalid_names = ", ".join(f"{get_tlv_type_name(tlv)} (0x{tlv:02X})" for tlv in sorted(set(invalid_field_tlvs)))
            report_logger.print_error(f"FAIL: Response MID {message_id} Invalid fields in recognized TLV(s): {invalid_names}")
        if structure_valid:
            report_logger.print_success(f"PASS: Response MID {message_id} End of Message TLV (0x00) is present with valid structure and is the final TLV")
        else:
            report_logger.print_error(f"FAIL: Response MID {message_id} End of Message TLV (0x00) is missing, malformed, or not final")
        valid = all((structure_valid, length_valid, mandatory_presence_valid, mandatory_count_valid, optional_count_valid, allowed_tlvs_valid, field_validation_valid))
        validation_passed = validation_passed and valid
    if not validated_packet_count:
        report_logger.print_error("FAIL: No post-recovery Topology Response packets were available for TLV validation")
        return False
    return validation_passed

def validate_topology_query_response_message_presence(query_response_details, step):
    """
    Syntax: validate_topology_query_response_message_presence(query_response_details, step)
    Description: Validate the presence of Topology Query and Response CMDUs.
    Parameters:
        query_response_details : Extracted Query and Response packet details.
        step : Report step number.
    Return Value: Query details, Response details, and one Boolean validation result.
    Example: validate_topology_query_response_message_presence(details, 1)
    """
    queries = [
        packet for packet in query_response_details
        if packet["message_type"] == MSG_TYPE_AP_TOPOLOGY_QUERY
    ]
    responses = [
        packet for packet in query_response_details
        if packet["message_type"] == MSG_TYPE_AP_TOPOLOGY_RESPONSE
    ]
    # Confirm both message types are available before attempting to match them.
    validation_passed = bool(queries) and bool(responses)
    report_logger.print_step(f"STEP {step}: Validate the presence of Topology Query and Response CMDUs in the captured packets")
    if queries:
        report_logger.print_success(f"PASS: Captured packets contain {len(queries)} Topology Query CMDU(s)")
    else:
        report_logger.print_error("FAIL: Captured packets contain no Topology Query CMDUs")
    if responses:
        report_logger.print_success(f"PASS: Captured packets contain {len(responses)} Topology Response CMDU(s)")
    else:
        report_logger.print_error("FAIL: Captured packets contain no Topology Response CMDUs")
    return queries, responses, validation_passed

def validate_topology_query_response_mid_match(queries, responses, step, iteration=None):
    """
    Syntax: validate_topology_query_response_mid_match(queries, responses, step)
    Description: Validate matching Query and Response MIDs and reversed peer addresses.
    Parameters:
        queries : Extracted Query packet details.
        responses : Extracted Response packet details.
        step : Report step number.
        iteration : Optional restart-cycle number.
    Return Value: Matched Response timing details and one Boolean validation result.
    Example: validate_topology_query_response_mid_match(queries, responses, 2)
    """
    # Ensure each Response is matched to at most one Query.
    used_responses = set()
    matching_query_mids = []
    missing_queries_by_exchange = defaultdict(list)
    response_times = []
    validation_passed = True
    for query in queries:
        # Match each Query to one Response with the same MID and reversed MACs.
        matches = [
            index for index, response in enumerate(responses)
            if index not in used_responses
            and response["msg_id"] == query["msg_id"]
            and response["src_mac"] == query["dst_mac"]
            and response["dst_mac"] == query["src_mac"]
        ]
        matching_response_found = bool(matches)
        validation_passed = validation_passed and matching_response_found
        if matching_response_found:
            matching_query_mids.append(query["msg_id"])
        else:
            exchange = f"Controller ({query['src_mac']}) <-> Extender ({query['dst_mac']})"
            missing_queries_by_exchange[exchange].append(query["msg_id"])
        if not matches:
            continue
        response_index = matches[0]
        response = responses[response_index]
        used_responses.add(response_index)
        response_times.append((response["msg_id"], response["timestamp"] - query["timestamp"]))
    # Responses not consumed by a Query indicate unsolicited or incorrectly paired traffic.
    unmatched_responses_by_exchange = defaultdict(list)
    for index, response in enumerate(responses):
        if index not in used_responses:
            exchange = f"Controller ({response['dst_mac']}) <-> Extender ({response['src_mac']})"
            unmatched_responses_by_exchange[exchange].append(response["msg_id"])
    validation_passed = validation_passed and all(
        index in used_responses for index in range(len(responses))
    )
    report_logger.print_step(f"STEP {step}: Validate matching Responses for captured Topology Queries")
    if matching_query_mids:
        report_logger.print_success(f"PASS: Topology Queries with matching Responses: {matching_query_mids}")
    for exchange, message_ids in missing_queries_by_exchange.items():
        iteration_text = f"Iteration {iteration}: " if iteration is not None else ""
        report_logger.print_error( f"FAIL: {iteration_text}No Topology Response for Topology Query from {exchange}: MIDs {message_ids}" )
    for exchange, message_ids in unmatched_responses_by_exchange.items():
        iteration_text = f"Iteration {iteration}: " if iteration is not None else ""
        report_logger.print_error( f"FAIL: {iteration_text}No Topology Query for Topology Response from {exchange}: MIDs {message_ids}" )
    return response_times, validation_passed

def validate_topology_query_response_interval(response_times, step):
    """
    Syntax: validate_topology_query_response_interval(response_times, step)
    Description: Validate that matched Topology Responses arrive within the configured timeout.
    Parameters:
        response_times : Matched Query/Response timing details.
        step : Report step number.
    Return Value: One Boolean validation result for all matched Responses.
    Example: validate_topology_query_response_interval(response_times, 3)
    """
    response_times_in_range = []
    response_times_out_of_range = []
    for message_id, response_time in response_times:
        # A valid response must follow its Query and arrive within the configured limit.
        if 0 <= response_time <= TOPOLOGY_RESPONSE_TIMEOUT:
            response_times_in_range.append((message_id, response_time))
        else:
            response_times_out_of_range.append((message_id, response_time))
    validation_passed = all(
        0 <= response_time <= TOPOLOGY_RESPONSE_TIMEOUT
        for _, response_time in response_times
    )
    report_logger.print_step(f"STEP {step}: Validate Topology Query-to-Response time intervals")
    if response_times_in_range:
        formatted_times = ", ".join(
            f"MID {message_id}: {response_time:.3f}s" for message_id, response_time in response_times_in_range
        )
        report_logger.print_success(f"PASS: Topology Responses arrived within {TOPOLOGY_RESPONSE_TIMEOUT:.3f}s ({formatted_times})")
    if response_times_out_of_range:
        formatted_times = ", ".join(
            f"MID {message_id}: {response_time:.3f}s" for message_id, response_time in response_times_out_of_range
        )
        report_logger.print_error(f"FAIL: Topology Responses exceeded the {TOPOLOGY_RESPONSE_TIMEOUT:.3f}s maximum ({formatted_times})")
    return validation_passed

def validate_topology_query_response_exchanges(query_response_details, controller_al_mac, extender_al_macs, step, discovery_details=None, iteration=None):
    """
    Syntax: validate_topology_query_response_exchanges(query_response_details, controller_al_mac, extender_al_macs, step, discovery_details=None, iteration=None)
    Description: Validate Controller/Extender Topology Query/Response exchanges after Discovery boundaries.
    Parameters:
        query_response_details : Extracted Query and Response packet details.
        controller_al_mac : Controller AL MAC address.
        extender_al_macs : Extender AL MAC addresses.
        step : Report step number.
        discovery_details : Optional Topology Discovery details.
        iteration : Optional restart-cycle number.
    Return Value: True when all exchanges pass; otherwise False.
    Example: validate_topology_query_response_exchanges(details, controller_mac, extender_macs, 1)
    """
    # Normalize MAC addresses before comparing packet and device details.
    controller_al_mac = controller_al_mac.lower()
    extender_al_macs = {al_mac.lower() for al_mac in extender_al_macs}

    if discovery_details is not None:
        # Ignore Query/Response traffic captured before each Extender's first Discovery.
        boundaries = {
            al_mac: get_first_topology_discovery_boundary(discovery_details, al_mac)
            for al_mac in extender_al_macs
        }
        # Every expected Extender must announce itself before its traffic is validated.
        missing_boundaries = {al_mac for al_mac, boundary in boundaries.items() if boundary is None}
        if missing_boundaries:
            report_logger.print_error("FAIL: No post-recovery Topology Discovery found for Extender AL MAC(s): " + ", ".join(sorted(missing_boundaries)))
            return False
        def after_discovery_boundaries(packet):
            return all(
                packet["timestamp"] >= boundaries.get(mac, float("-inf"))
                for mac in (packet["src_mac"], packet["dst_mac"])
            )

        eligible_queries = [
            packet for packet in query_response_details
            if packet["message_type"] == MSG_TYPE_AP_TOPOLOGY_QUERY and after_discovery_boundaries(packet)
        ]
        ignored_queries = [
            packet for packet in query_response_details
            if packet["message_type"] == MSG_TYPE_AP_TOPOLOGY_QUERY and not after_discovery_boundaries(packet)
        ]
        eligible_query_times = defaultdict(list)
        for query in eligible_queries:
            eligible_query_times[(query["msg_id"], query["src_mac"], query["dst_mac"])].append(query["timestamp"])
        ignored_query_keys = {
            (query["msg_id"], query["src_mac"], query["dst_mac"])
            for query in ignored_queries
        }
        # Exclude only Responses paired with pre-Discovery Queries; retain others for MID validation.
        eligible_responses = []
        for response in query_response_details:
            if response["message_type"] != MSG_TYPE_AP_TOPOLOGY_RESPONSE or not after_discovery_boundaries(response):
                continue
            query_key = (response["msg_id"], response["dst_mac"], response["src_mac"])
            if (
                any(timestamp <= response["timestamp"] for timestamp in eligible_query_times.get(query_key, []))
                or query_key not in ignored_query_keys
            ):
                eligible_responses.append(response)
        query_response_details = eligible_queries + eligible_responses
    if len(extender_al_macs) > 1:
        # Check MID uniqueness across all configured Controller–Extender pairs before splitting exchanges.
        pair_details = [
            packet for packet in query_response_details
            if (
                packet["src_mac"] == controller_al_mac and packet["dst_mac"] in extender_al_macs
            ) or (
                packet["dst_mac"] == controller_al_mac and packet["src_mac"] in extender_al_macs
            )
        ]
        exchanges_valid = validate_topology_query_mid_uniqueness(pair_details)
        if not exchanges_valid:
            report_logger.print_error("FAIL: Outstanding Topology Query MIDs are not unique per originator")
        for extender_al_mac in sorted(extender_al_macs):
            report_logger.print_title(f"Validate Controller ({controller_al_mac}) <-> Extender ({extender_al_mac}) exchange")
            if not validate_topology_query_response_exchanges( filter_topology_packets_by_device_pair( query_response_details, controller_al_mac, extender_al_mac ), controller_al_mac, [extender_al_mac], step, iteration=iteration, ):
                exchanges_valid = False
        return exchanges_valid
    if len(extender_al_macs) == 1:
        # Limit single-Extender validation to the configured device pair.
        query_response_details = filter_topology_packets_by_device_pair( query_response_details, controller_al_mac, next(iter(extender_al_macs)), )
    # Execute each validation stage in sequence.
    queries, responses, presence_valid = validate_topology_query_response_message_presence( query_response_details, f"{step}.1" )
    response_times, mid_valid = validate_topology_query_response_mid_match( queries, responses, f"{step}.2", iteration=iteration )
    # Check that matched Responses arrive within the configured timeout.
    interval_valid = validate_topology_query_response_interval(response_times, f"{step}.3")
    mids_unique = validate_topology_query_mid_uniqueness(query_response_details)
    report_logger.print_step(f"STEP {step}.4: Validate Topology Query Message ID uniqueness")
    if mids_unique:
        report_logger.print_success("PASS: Every Topology Query uses a unique Message ID")
    else:
        report_logger.print_error("FAIL: One or more Topology Queries use a duplicate Message ID")
    # The exchange passes only when every validation stage succeeds.
    return all((presence_valid, mid_valid, interval_valid, mids_unique))

def validate_topology_query_mid_uniqueness(query_response_details):
    """
    Syntax: validate_topology_query_mid_uniqueness(query_response_details)
    Description: Validate outstanding Query MIDs independently for each originator.
    Parameters:
        query_response_details : Extracted Topology Query and Response packet details.
    Return Value: True when Query MIDs are unique for each originator; otherwise False.
    Example: validate_topology_query_mid_uniqueness(details)
    """
    queries = [
        packet for packet in query_response_details
        if packet["message_type"] == MSG_TYPE_AP_TOPOLOGY_QUERY
    ]
    if not queries:
        return False
    responses = [
        packet for packet in query_response_details
        if packet["message_type"] == MSG_TYPE_AP_TOPOLOGY_RESPONSE
    ]
    # Track outstanding MIDs separately for each Query-originating device.
    outstanding = {}
    # Process Queries chronologically so duplicate MID reuse can be evaluated correctly.
    for query in sorted(queries, key=lambda packet: packet["timestamp"]):
        originator = query["src_mac"].lower()
        key = (originator, query["msg_id"])
        if key in outstanding:
            previous_query = outstanding[key]
            completed = any(
                response["msg_id"] == previous_query["msg_id"]
                and response["src_mac"].lower() == previous_query["dst_mac"].lower()
                and response["dst_mac"].lower() == previous_query["src_mac"].lower()
                and previous_query["timestamp"] <= response["timestamp"] <= query["timestamp"]
                for response in responses
            )
            if not completed:
                return False
        outstanding[key] = query
    return True

def validate_topology_response_tlv_format(tlv_type, value, length):
    """
    Syntax: validate_topology_response_tlv_format(tlv_type, value, length)
    Description: Validate the length and field values of one Topology Response TLV.
    Parameters:
        tlv_type : Response TLV type.
        value : Response TLV value bytes.
        length : Declared Response TLV length.
    Return Value: True when the TLV has valid structure and fields; otherwise False.
    Example: validate_topology_response_tlv_format(TLV_TYPE_DEVICE_INFORMATION, value, len(value))
    """
    # Reject truncated values before applying TLV-specific checks.
    if length != len(value) or (tlv_type == 0x00 and length != 0):
        return False
    if tlv_type == 0x00:
        return True
    if tlv_type == TLV_TYPE_DEVICE_INFORMATION:
        # Validate each device record and its variable media-information field.
        if length < 7:
            return False
        count = value[6]
        offset = 7
        for _ in range(count):
            if offset + 9 > length:
                return False
            media_info_length = value[offset + 8]
            offset += 9
            if offset + media_info_length > length:
                return False
            offset += media_info_length
        return offset == length
    if tlv_type == TLV_TYPE_DEVICE_BRIDGING_CAPABILITY:
        # Validate bridge records and their advertised interfaces.
        if not value:
            return False
        offset = 1
        for _ in range(value[0]):
            if offset + 1 > length:
                return False
            interface_count = value[offset]
            offset += 1 + (6 * interface_count)
            if offset > length:
                return False
        return offset == length
    if tlv_type == TLV_TYPE_SUPPORTED_SERVICE:
        return bool(value) and value[0] == length - 1 and all(service in {0x00, 0x01} for service in value[1:])
    if tlv_type == TLV_TYPE_AP_OPERATIONAL_BSS:
        # Validate each radio, BSS record, and variable SSID field.
        if length < 1:
            return False
        offset = 1
        for _ in range(value[0]):
            if offset + 7 > length:
                return False
            bss_count = value[offset + 6]
            offset += 7
            for _ in range(bss_count):
                if offset + 7 > length:
                    return False
                ssid_length = value[offset + 6]
                offset += 7
                if ssid_length > 32 or offset + ssid_length > length:
                    return False
                offset += ssid_length
        return offset == length
    if tlv_type == TLV_TYPE_ASSOCIATED_CLIENTS:
        if length < 1:
            return False
        offset = 1
        for _ in range(value[0]):
            if offset + 8 > length:
                return False
            client_count = int.from_bytes(value[offset + 6:offset + 8], "big")
            offset += 8
            record_length = 8 * client_count
            if offset + record_length > length:
                return False
            offset += record_length
        return offset == length
    if tlv_type == QUERY_PROFILE_TLV:
        return length == 1 and value[0] in {0x01, 0x02, 0x03}
    if tlv_type == TLV_TYPE_BSS_CONFIG_REPORT:
        if length < 1:
            return False
        offset = 1
        for _ in range(value[0]):
            if offset + 7 > length:
                return False
            offset += 6
            bss_count = value[offset]
            offset += 1
            for _ in range(bss_count):
                if offset + 9 > length:
                    return False
                flags = value[offset + 6]
                ssid_length = value[offset + 8]
                if flags & 0x03 or value[offset + 7] or ssid_length > 32 or offset + 9 + ssid_length > length:
                    return False
                offset += 9 + ssid_length
        return offset == length
    if tlv_type in {
        # Extension TLVs require a non-empty payload.
        TLV_TYPE_AGENT_AP_MLD_CONFIGURATION,
        TLV_TYPE_BACKHAUL_STA_MLD_CONFIGURATION,
        TLV_TYPE_ASSOCIATED_STA_MLD_CONFIGURATION,
        TLV_TYPE_TID_TO_LINK_MAPPING_POLICY,
    }:
        return length > 0
    if tlv_type == TLV_TYPE_BACKHAUL_STA_RADIO_CAPABILITIES:
        if length < 7:
            return False
        flags = value[6]
        if flags & 0x7F:
            return False
        return length == 13 if flags & 0x80 else length == 7
    if tlv_type == TLV_TYPE_NON_1905_NEIGHBOR_DEVICE_LIST:
        return length >= 6 and (length - 6) % 6 == 0
    if tlv_type == TLV_TYPE_1905_NEIGHBOR_DEVICE_LIST:
        return length >= 6 and (length - 6) % 7 == 0
    return False

