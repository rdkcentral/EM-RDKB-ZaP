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

from rdkbmeshzap.common_utils import device_utils, report_logger

def validate_device_accessibility(initialize):
    """
    Validate SSH accessibility for every configured testbed device.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when all configured devices are accessible.
    Example: validate_device_accessibility(initialize)
    """
    devices = initialize.get_testbed_devices()
    validation_result = True
    report_logger.print_title(f"Validating accessibility of {len(devices)} configured devices")
    for device in devices:
        report_logger.print_info(f"INFO: Connecting to {device}")
        try:
            connected = initialize.connect_with_device(device)
            if connected is False:
                raise RuntimeError("connection API returned False")
        except Exception as error:
            validation_result = False
            report_logger.print_error(f"FAIL: {device} accessibility validation failed: {error}")
        else:
            connection_type = initialize.read_from_database(device, "connection")
            report_logger.print_success(f"PASS: {device} is accessible through {connection_type.upper()}")
    return validation_result

def retrieve_and_store_runtime_data(initialize):
    """
    Syntax: retrieve_and_store_radio_macs(initialize)
    Description:
        Discover and store runtime device parameters for the controller
        and all enabled extenders.
        This includes the managed backhaul interface and radio MACs.
        Match every BSSID returned by get_fronthaul_bssids() against
        the MAC addresses of wifi0, wifi1, and wifi2, then store the
        validated radio MAC addresses in the database.
    Parameters:
        initialize - Testbed interface used to access devices.
    Return Value:
        None on success; False when retrieval or validation fails.
    """
    report_logger.print_title("Update the runtime database for the controller and enabled extenders")
    try:
        # Controller
        devices = ["controller"]
        # Enabled extenders
        devices.extend(device_utils.get_enabled_extenders(initialize))
        report_logger.print_title(f"Runtime parameter discovery started for {len(devices)} device(s): {', '.join(devices)}")
        interfaces = ["wifi0", "wifi1", "wifi2"]
        radio_db_keys = {
            "wifi0": "2g_radio_mac",
            "wifi1": "5g_radio_mac",
            "wifi2": "6g_radio_mac"
        }
        for device in devices:
            report_logger.print_title(f"Update the Runtime database for {device}")
            report_logger.print_info(f"INFO: [{device}] Retrieving 2G, 5G, and 6G fronthaul BSSIDs")
            backhaul_interface = initialize.read_from_database(device, "backhaul_mld_interface")
            if not backhaul_interface:
                report_logger.print_error(f"FAIL: [{device}] backhaul_mld_interface is missing from platform.yaml")
                return False
            backhaul_info = initialize.get_iw_interface_details(device, backhaul_interface)
            mesh_ssid = str(initialize.read_from_database("controller", "mesh_backhaul_ssid")).strip()
            if (
                not backhaul_info["exists"]
                or backhaul_info["type"].lower() not in {"ap", "ap/vlan"}
                or backhaul_info["ssid"].strip() != mesh_ssid
            ):
                report_logger.print_error(f"FAIL: [{device}] Invalid backhaul MLD interface data; runtime database update failed")
                return False
            try:
                initialize.db_obj.write_into_database(
                    device, "backhaul_mld_interface", backhaul_interface)
            except Exception as error:
                report_logger.print_error(f"FAIL: [{device}] Failed to write backhaul_mld_interface to the runtime database: {error}")
                return False
            report_logger.print_info(f"INFO: [{device}] Stored backhaul_mld_interface = {backhaul_interface}")
            bssids = initialize.get_fronthaul_bssids(device, "cli")
            if len(bssids) < 3:
                report_logger.print_error(f"FAIL: Expected 3 fronthaul BSSIDs for {device}, but found {len(bssids)}: {bssids}")
                return False
            report_logger.print_info(f"INFO: [{device}] Fronthaul BSSIDs received: {bssids}")
            bssids = [
                mac.strip().lower()
                for mac in bssids]
            interface_macs = {}
            for iface in interfaces:
                try:
                    iw_output = initialize.get_iw_dev_interface_info(
                        device, iface)
                except Exception as error:
                    if "No such device" in str(error):
                        raise RuntimeError(f"{device}: {iface} is not available") from error
                    raise RuntimeError(f"{device}: failed to read {iface}: {error}") from error
                actual_mac = None
                for line in iw_output.splitlines():
                    line = line.strip()
                    if line.startswith("addr "):
                        actual_mac = line.split()[1].strip().lower()
                        break
                if actual_mac is None:
                    raise RuntimeError(f"Could not find MAC address for {device} interface {iface}")
                interface_macs[iface] = actual_mac
            matched = {}
            for bssid in bssids:
                matching_interface = None
                for iface, interface_mac in interface_macs.items():
                    if bssid == interface_mac:
                        matching_interface = iface
                        break
                if matching_interface is None:
                    raise RuntimeError(f"{device}: BSSID {bssid} was not found in any radio interface. Interface MACs: {interface_macs}")
                matched[matching_interface] = bssid
            if len(matched) != 3:
                raise RuntimeError(f"{device}: Expected 3 unique radio MAC matches, but found {len(matched)}. Matches: {matched}")
            for iface, database_key in radio_db_keys.items():
                try:
                    initialize.db_obj.write_into_database(device, database_key, matched[iface])
                except Exception as error:
                    report_logger.print_error(f"FAIL: [{device}] Failed to write {database_key} from {iface} to the runtime database: {error}")
                    return False
            report_logger.print_success(f"PASS: [{device}] Stored 2g_radio_mac = {matched['wifi0']}")
            report_logger.print_success(f"PASS: [{device}] Stored 5g_radio_mac = {matched['wifi1']}")
            report_logger.print_success(f"PASS: [{device}] Stored 6g_radio_mac = {matched['wifi2']}")
        report_logger.print_success(f"PASS: Successfully retrieved and stored runtime device parameters for {len(devices)} device(s)")
    except Exception as e:
        report_logger.print_error(f"FAIL: Radio MAC retrieval and storage failed: {e}")
        return False

def validate_fronthaul_mld_configuration(initialize):
    """
    Syntax: validate_fronthaul_mld_configuration(initialize)
    Description: Validate the configured fronthaul MLD SSID, link IDs, and
                 link MACs against the device radios on all enabled devices.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when each fronthaul MLD has the expected SSID and its
                  link MACs match the device radio MACs.
    Example: validate_fronthaul_mld_configuration(initialize)
    """
    expected_ssid = initialize.read_from_database("controller", "default_ssid")
    if not expected_ssid:
        report_logger.print_error("FAIL: controller: default_ssid is missing or empty")
        return False
    expected_ssid = str(expected_ssid).strip()
    expected_link_ids = {0, 1, 2}
    validation_result = True
    for device in ["controller"] + device_utils.get_enabled_extenders(initialize):
        device_failed = False
        try:
            interface = initialize.read_from_database(device, "fronthaul_mld_interface")
            if not interface:
                raise ValueError(f"fronthaul_mld_interface is missing for {device}")
            info = initialize.get_iw_interface_details(device, interface)
            if not info["exists"] or info["ssid"].strip() != expected_ssid:
                validation_result = False
                device_failed = True
                report_logger.print_error(f"FAIL: {device}: Invalid fronthaul MLD SSID on {interface}")
            if info["link_ids"] != expected_link_ids:
                validation_result = False
                device_failed = True
                report_logger.print_error(f"FAIL: {device}: expected {interface} link IDs {sorted(expected_link_ids)}, found {sorted(info['link_ids'])}")
                continue
            radio_interfaces = {}
            for radio_index in range(3):
                radio_interface = f"wifi{radio_index}"
                radio_info = initialize.get_iw_interface_details(device, radio_interface)
                radio_mac = radio_info["addr"].lower()
                if not radio_info["exists"] or not radio_mac:
                    validation_result = False
                    device_failed = True
                    report_logger.print_error(f"FAIL: {device}: radio interface {radio_interface} is missing or has no MAC address")
                    continue
                if radio_mac in radio_interfaces:
                    validation_result = False
                    device_failed = True
                    report_logger.print_error(f"FAIL: {device}: duplicate radio MAC {radio_mac} on {radio_interface} and {radio_interfaces[radio_mac]}")
                    continue
                radio_interfaces[radio_mac] = radio_interface
            matched_radios = set()
            for link_id in sorted(expected_link_ids):
                mld_mac = info["link_macs"].get(link_id, "").lower()
                radio_interface = radio_interfaces.get(mld_mac)
                if not mld_mac or not radio_interface:
                    validation_result = False
                    device_failed = True
                    report_logger.print_error(f"FAIL: {device}: link ID {link_id} MAC {mld_mac or 'missing'} does not match any radio interface")
                    continue
                if radio_interface in matched_radios:
                    validation_result = False
                    device_failed = True
                    report_logger.print_error(f"FAIL: {device}: multiple MLD links map to {radio_interface}")
                    continue
                matched_radios.add(radio_interface)
            if matched_radios != set(radio_interfaces.values()):
                validation_result = False
                device_failed = True
                report_logger.print_error(f"FAIL: {device}: fronthaul MLD links do not map one-to-one to wifi0, wifi1, and wifi2")
            if not device_failed:
                report_logger.print_success(f"PASS: {device}: Valid fronthaul MLD SSID, link IDs, and radio mapping")
        except Exception as error:
            validation_result = False
            report_logger.print_error(f"FAIL: {device}: fronthaul MLD validation failed: {error}")
    return validation_result

def validate_iot_vap_configurations(initialize):
    """
    Syntax: validate_iot_vap_configurations(initialize)
    Description: Validate IoT VAP interfaces and SSIDs on all enabled devices.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when all expected IoT VAPs are valid.
    Example: validate_iot_vap_configurations(initialize)
    """
    devices = ["controller"] + device_utils.get_enabled_extenders(initialize)
    iot_ssid = initialize.read_from_database("controller", "iot_ssids")
    if not isinstance(iot_ssid, str) or not iot_ssid.strip():
        report_logger.print_error("FAIL: iot_ssids is missing or empty in platform.yaml")
        return False
    iot_ssid = iot_ssid.strip()
    validation_result = True
    for device in devices:
        device_failed = False
        try:
            for radio in range(3):
                interface = f"wifi{radio}.2"
                info = initialize.get_iw_interface_details(device, interface)
                if not info["exists"] or info["ssid"] != iot_ssid:
                    validation_result = False
                    device_failed = True
                    report_logger.print_error(f"FAIL: {device}: IoT interface {interface} is missing or has incorrect SSID")
        except Exception as error:
            validation_result = False
            device_failed = True
            report_logger.print_error(f"FAIL: {device}: VAP validation failed: {error}")
        if not device_failed:
            report_logger.print_success(f"PASS: {device}: All IoT VAP interfaces are valid")
    return validation_result

def validate_backhaul_mld_and_station_interfaces(initialize):
    """
    Validate backhaul MLD APs and Extender station interfaces.

    The configured backhaul MLD on each device must be an AP advertising the
    configured mesh SSID. Each enabled Extender's backhaul station interface
    must exist and be managed.
    """
    mesh_ssid = initialize.read_from_database("controller", "mesh_backhaul_ssid")
    if not isinstance(mesh_ssid, str) or not mesh_ssid.strip():
        report_logger.print_error("FAIL: mesh_backhaul_ssid is missing or empty in platform.yaml")
        return False
    mesh_ssid = mesh_ssid.strip()
    extenders = device_utils.get_enabled_extenders(initialize)
    if not extenders:
        report_logger.print_error("FAIL: No enabled Extenders are configured")
        return False
    validation_result = True
    for device in ["controller"] + extenders:
        try:
            interface = initialize.read_from_database(device, "backhaul_mld_interface")
            if not interface:
                raise ValueError(f"backhaul_mld_interface is missing for {device}")
            info = initialize.get_iw_interface_details(device, interface)
            if not info["exists"] or info["type"].lower() not in {"ap", "ap/vlan"} or info["ssid"].strip() != mesh_ssid:
                validation_result = False
                report_logger.print_error(f"FAIL: {device}: {interface} is missing, not an AP, or has an incorrect mesh SSID")
            else:
                report_logger.print_success(f"PASS: {device}: Valid backhaul MLD AP {interface}")
        except Exception as error:
            validation_result = False
            report_logger.print_error(f"FAIL: {device}: backhaul MLD validation failed: {error}")
    for extender in extenders:
        try:
            interface = initialize.read_from_database(extender, "backhaul_interface")
            if not interface:
                raise ValueError(f"backhaul_interface is missing for {extender}")
            info = initialize.get_iw_interface_details(extender, interface)
            if not info["exists"] or info["type"].lower() != "managed" or info["four_addr"] != "on":
                validation_result = False
                report_logger.print_error(f"FAIL: {extender}: {interface} is missing or has invalid station/4-address configuration")
            else:
                report_logger.print_success(f"PASS: {extender}: Valid backhaul station interface {interface}")
        except Exception as error:
            validation_result = False
            report_logger.print_error(f"FAIL: {extender}: backhaul station validation failed: {error}")
    return validation_result

def validate_extender_parent_connections(initialize):
    """
    Syntax: validate_extender_parent_connections(initialize)
    Description: Validate the parent-device connections of all enabled Extenders by verifying their current wireless interface connections. Reuse interface snapshots to avoid repeated device queries.
    Parameters: initialize - Testbed initialization object used to access the controller and enabled Extenders.
    Return Value: True if all enabled Extenders are connected to their expected parent devices; otherwise, False.
    Example: validate_extender_parent_connections(initialize)
    """
    extenders = device_utils.get_enabled_extenders(initialize)
    if not extenders:
        report_logger.print_info("INFO: No enabled Extenders are configured")
        return True
    devices = ["controller", *extenders]
    iw_dev_snapshot = {}
    for device in devices:
        try:
            iw_dev_snapshot[device] = device_utils.parse_iw_dev_output(initialize.get_iw_dev_info(device))
        except Exception as error:
            report_logger.print_info(f"INFO: {device}: unable to read wireless interfaces: {error}")
            iw_dev_snapshot[device] = {}
    validation_result = True
    for extender in extenders:
        parent, bssid = device_utils.get_extender_parent_device(
            initialize, extender, devices, iw_dev_snapshot=iw_dev_snapshot
        )
        if not parent or parent == extender:
            validation_result = False
            report_logger.print_error(f"FAIL: {extender} is not connected to a testbed device (BSSID: {bssid or 'unknown'})")
        else:
            report_logger.print_success(f"PASS: {extender} is connected to {parent} through {bssid}")
    return validation_result

def validate_unified_wifi_mesh_database(initialize):
    """
    Verify the OneWifiMesh SQLite database is accessible and contains required tables.
    """
    try:
        table_exists = initialize.check_unified_wifi_mesh_database("controller")
    except Exception as error:
        report_logger.print_error(f"FAIL: OneWifiMesh SQLite database check failed ({type(error).__name__})")
        return False
    if not table_exists:
        report_logger.print_error("FAIL: OneWifiMesh SQLite database is missing one or more required tables")
        return False
    report_logger.print_success("PASS: OneWifiMesh SQLite database is readable and contains required tables")
    return True

def validate_mesh_service_status(initialize):
    """
    Syntax: validate_mesh_service_status(initialize)
    Description: Validate required mesh services on the controller and enabled extenders.
    Parameters: initialize - Testbed initialization and device interface.
    Return Value: True when mesh service validation completes successfully.
    Example: validate_mesh_service_status(initialize)
    """
    validation_result = True
    report_logger.print_info("INFO: Validating services on controller")
    if device_utils.verify_controller_services(initialize) is False:
        validation_result = False
    else:
        report_logger.print_success("PASS: controller mesh services are active")
    for extender in device_utils.get_enabled_extenders(initialize):
        report_logger.print_info(f"INFO: Validating services on {extender}")
        if device_utils.verify_extender_services(initialize, extender) is False:
            validation_result = False
        else:
            report_logger.print_success(f"PASS: {extender} mesh services are active")
    return validation_result