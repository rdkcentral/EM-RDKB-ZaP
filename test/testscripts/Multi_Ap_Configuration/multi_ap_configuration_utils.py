# Copyright 2026 RDK Management
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
# http://www.apache.org/licenses/LICENSE-2.0

from packet_analyzer.packet_dissector import (
    check_message_presence,
    check_tlv_presence,
    reassemble_packets,
)
from packet_analyzer.message_verify import get_message_type_name
from rdkbmeshzap.common_utils import report_logger

def validate_agent_traffic(initialize,capture_paths,message_types,message_tlv_types=None,):
    """Validate expected Agent CMDUs and, when provided, their required TLVs."""
    try:
        controller_mac = initialize.get_al_mac_address("controller", "cli")
    except Exception as error:
        report_logger.print_error(f"FAIL: Could not read Controller AL MAC: {error}")
        return False
    validation_passed = True
    for extender, capture_path in capture_paths.items():
        if not capture_path:
            report_logger.print_error(f"FAIL: No packet capture is available for {extender}")
            validation_passed = False
            continue
        try:
            agent_mac = initialize.get_al_mac_address(extender, "cli")
            packets = reassemble_packets(capture_path)
            if message_tlv_types is None:
                found_message_types = [
                    message_type
                    for message_type in message_types
                    if any(
                        check_message_presence(
                            packets, message_type, src_mac=source, dst_mac=destination
                        )
                        for source, destination in (
                            (controller_mac, agent_mac),
                            (agent_mac, controller_mac),
                        )
                    )
                ]
                if not found_message_types:
                    report_logger.print_error(f"FAIL: No expected Controller/{extender} IEEE 1905 traffic in {capture_path}")
                    validation_passed = False
                else:
                    for message_type in found_message_types:
                        message_name = get_message_type_name(message_type)
                        report_logger.print_success(f"PASS: Validated IEEE 1905 traffic for {extender}: {message_name} (CMDU 0x{message_type:04X})")
                continue
            for message_type in message_types:
                message_payloads = []
                for source, destination in (
                    (controller_mac, agent_mac),
                    (agent_mac, controller_mac),
                ):
                    message_payloads.extend(
                        check_message_presence(
                            packets, message_type, src_mac=source, dst_mac=destination
                        ) or []
                    )
                if not message_payloads:
                    report_logger.print_error(f"FAIL: CMDU 0x{message_type:04X} was not captured for {extender}")
                    validation_passed = False
                    continue
                report_logger.print_success(f"PASS: CMDU 0x{message_type:04X} was captured for {extender}")
                tlv_type = message_tlv_types.get(message_type)
                if tlv_type is None:
                    continue
                if any(
                    not check_tlv_presence(payload, tlv_type)
                    for payload in message_payloads
                ):
                    report_logger.print_error(f"FAIL: TLV 0x{tlv_type:02X} was missing from CMDU 0x{message_type:04X} for {extender}")
                    validation_passed = False
                else:
                    report_logger.print_success(f"PASS: TLV 0x{tlv_type:02X} was present in CMDU 0x{message_type:04X} for {extender}")
        except Exception as error:
            report_logger.print_error(f"FAIL: Could not validate IEEE 1905 traffic for {extender}: {error}")
            validation_passed = False
            continue
    return validation_passed


