# Test Case 1: EM_TopologyQueryResponse_AfterControllerReboot

## Objective

Verify that valid IEEE 1905 Topology Query and Topology Response exchanges resume between the Controller and all Extenders after Controller reboot.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Topology Query (`0x0002`) and Topology Response (`0x0003`) |
| Recovery Trigger | Controller reboot |
| Maximum Query-to-Response Interval | 1 second |
| Topology Propagation Observation Period | 60 seconds after recovery |
| Network Topology | Controller and Extenders in a hybrid EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | All required devices and AL MAC addresses are available. |
| 2 | Record the current Controller boot identifier. | N/A | A valid pre-reboot boot identifier is stored. |
| 3 | Issue the Controller reboot command. | N/A | The reboot command completes and the Controller begins rebooting. |
| 4 | Recover the Controller after the reboot transition. | N/A | The Controller becomes reachable and recovers successfully. |
| 5 | Start the IEEE1905 capture. | N/A | Capture starts successfully on the Controller. |
| 6 | Keep the capture active. | Recover all Extenders concurrently. | Every Extender becomes reachable and recovers successfully. |
| 7 | Capture topology traffic for 60 seconds after recovery. | Remain operational. | The complete topology propagation period is captured. |
| 8 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Extract Topology Query and Response packets from the capture. | N/A | Topology Query and Response packets are present for each Extender. |
| 10 | Validate Query/Response exchanges: (1) Query/Response message presence, (2) source and destination AL MAC direction, (3) matching Message IDs, and (4) Query-to-Response timing within one second. | N/A | Each Extender passes all four exchange-validation checks. |
| 11 | Stop any active capture during cleanup. | N/A | No capture remains active after the test. |

---

# Test Case 2: EM_TopologyQueryResponse_AfterExtenderReboots

## Objective

Verify that all EasyMesh Extenders recover after concurrent reboots and
resume valid IEEE 1905 Topology Query and Topology Response exchanges with the
Controller.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Topology Query and Topology Response |
| Recovery Trigger | Concurrent reboot of all Extenders |
| Maximum Query-to-Response Interval | 1 second |
| Topology Propagation Observation Period | 60 seconds after recovery |
| Network Topology | Controller and  Extenders in an active EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | Every enabled device has a valid AL MAC address. |
| 2 | N/A | Record the current boot identifier for every enabled Extender. | A valid pre-reboot boot identifier is stored for each Extender. |
| 3 | N/A | Reboot all Extenders concurrently. | Every reboot command completes successfully. |
| 4 | Start the IEEE1905 capture. | N/A | Capture starts successfully on the Controller. |
| 5 | Keep the capture active. | Recover all rebooted Extenders concurrently. | Every Extender reconnects successfully. |
| 6 | Continue capturing IEEE1905 traffic for 60 seconds after recovery. | Remain operational after recovery. | The complete topology propagation period is captured. |
| 7 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 8 | Extract Topology Query and Response packets from the capture. | N/A | Topology Query and Response packets are available for exchange validation. |
| 9 | After each Extender's first post-reboot Topology Discovery, validate: (1) Query/Response message presence, (2) source and destination AL MAC direction, (3) matching Message IDs and Query MID uniqueness, and (4) Query-to-Response timing within one second. | N/A | Every Extender passes all four post-Discovery exchange-validation checks. Queries before an Extender's first post-reboot Topology Discovery are not treated as failures. |
| 10 | Stop any active capture during cleanup. | N/A | No capture remains active after the test. |

---

# Test Case 3: EM_TopologyQueryResponse_AfterEMAgentRestart

## Objective

Verify that restarting `em_agent` on all Extenders triggers valid
Topology Query and Response exchanges after service recovery.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Service Under Test | Extender `em_agent` |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.
5. The Extender `em_agent` service is configured and can be restarted and verified.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Topology Query and Topology Response |
| Recovery Trigger | `em_agent` restart on all Extenders |
| Service Recovery Timeout | 60 seconds |
| Topology Propagation Observation Period | 60 seconds after service recovery |
| Maximum Query-to-Response Interval | 1 second |
| Network Topology | Controller and Extenders in an active EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | All required identifiers are available. |
| 2 | N/A | Identify the configured `em_agent` service and record core dump baselines. | The service is configured and baselines are recorded. |
| 3 | N/A | Restart `em_agent` concurrently on all Extenders. | Every service restart succeeds. |
| 4 | Start the IEEE1905 capture. | N/A | Capture starts successfully on the Controller. |
| 5 | N/A | Verify `em_agent` recovery concurrently. | The service is active on every Extender. |
| 6 | Capture topology traffic for 60 seconds after service recovery. | Remain operational. | The complete topology propagation period is captured. |
| 7 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully. |
| 8 | N/A | Check all Extenders for new core dumps. | No new core dumps are found. |
| 9 | Extract Topology Query and Response details from the capture. | N/A | Query and Response message counts are reported. |
| 10 | Validate Query/Response exchanges: (1) Query/Response message presence, (2) source and destination AL MAC direction, (3) matching Message IDs and Query MID uniqueness, and (4) Query-to-Response timing within one second. | N/A | Every Extender passes all four exchange-validation checks. |
| 11 | Stop any active capture during cleanup. | N/A | No capture remains active after the test. |

---

# Test Case 4: EM_TopologyQueryResponse_Consecutive_EMAgentRestart

## Objective

Verify that Topology Query and Response exchanges remain valid across five
consecutive `em_agent` restart and recovery cycles.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Service Under Test | Extender `em_agent` |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.
5. The Extender `em_agent` service is configured and can be restarted and verified.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Topology Query and Topology Response |
| Recovery Trigger | `em_agent` restart on all Extenders |
| Number of Cycles | 5 |
| Topology Propagation Observation Period | 60 seconds per cycle |
| Capture Method | One independent capture per cycle |
| Maximum Query-to-Response Interval | 1 second |
| Network Topology | Controller and Extenders in an active EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | All required devices and identifiers are available. |
| 2 | N/A | Identify the configured `em_agent` service and record core dump baselines. | The service is configured and baselines are recorded. |
| 3 | N/A | Restart `em_agent` concurrently on all Extenders for the current cycle. | Every restart succeeds. |
| 4 | Start a new IEEE1905 capture for the current cycle. | N/A | A unique capture starts successfully. |
| 5 | N/A | Verify `em_agent` recovery on all Extenders. | The service is active on every Extender. |
| 6 | Capture topology traffic for 60 seconds after service recovery. | Remain operational. | The full topology propagation period is captured. |
| 7 | Stop and download the current cycle IEEE1905 capture. | N/A | The cycle capture is stopped and downloaded successfully. |
| 8 | N/A | Check all Extenders for new core dumps. | No new core dumps are found. |
| 9 | Extract Topology Query and Response packets for the current cycle. | N/A | Query and Response details are available for validation. |
| 10 | Validate Query/Response exchanges for the current cycle: (1) Query/Response message presence, (2) source and destination AL MAC direction, (3) matching Message IDs and Query MID uniqueness, and (4) Query-to-Response timing within one second. | N/A | The current cycle passes all four exchange-validation checks. |
| 11 | Repeat Steps 3-10 until five cycles complete. | Repeat restart and recovery. | All five cycles pass independently. |
| 12 | Stop any active capture during cleanup. | N/A | No cycle capture remains active. |

---

# Test Case 5: EM_TopologyQueryResponse_Post_ExtenderRemoval

## Objective

Verify that Topology Query and Response exchanges remain valid for reachable
Extenders after one Extender is removed and all remaining Extenders reboot.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | At least two EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Power Control | Configured Extender power controller |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.
5. Power-control ports are configured for all Extenders.
6. The topology is verified before removal, and the target is a leaf Extender
   with no downstream devices.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Topology Query and Topology Response |
| Topology Change | Remove one randomly selected leaf Extender |
| Recovery Trigger | Concurrent reboot of all remaining Extenders |
| Topology Propagation Observation Period | 60 seconds after recovery |
| Expected Exchange Set | Controller and reachable Extenders only |
| Network Topology | Controller and at least two Extenders |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | All required devices and identifiers are available. |
| 2 | N/A | Select a leaf Extender with no downstream devices for removal. | The target can be removed without disconnecting any Extender that must be rebooted and validated. |
| 3 | N/A | Power off the target Extender. | The target Extender becomes unavailable. |
| 4 | N/A | Record the current boot identifier for every remaining Extender. | A valid pre-reboot identifier is stored for each remaining Extender. |
| 5 | N/A | Reboot all remaining Extenders concurrently. | Every reboot command completes successfully. |
| 6 | Start the IEEE1905 capture. | Recover all remaining Extenders concurrently. | Capture starts during recovery and every reachable Extender recovers successfully. |
| 7 | Capture topology traffic for 60 seconds after recovery. | Keep the target Extender unavailable. | The complete topology propagation period is captured. |
| 8 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Validate Query/Response source and destination AL MACs, Message IDs, reversed MAC direction, matching packets, and packet timestamps for each remaining Extender after its first post-recovery Topology Discovery. | N/A | Each remaining Extender exchanges valid post-Discovery Query/Response messages with the Controller. Queries addressed to the removed Extender may remain unanswered, but no Response originates from its AL MAC. |
| 10 | N/A | Restore power to the removed Extender. | Device power is restored even if validation fails. |

---

# Test Case 6: EM_TopologyQueryResponse_TLV_Validation

## Objective

Verify the TLVs in every captured Topology Query and Topology Response,
including TLV types, cardinality, lengths, values, and proper termination.

## Test Type

**Positive**

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Packet Analyzer | IEEE 1905 TLV parser and validation utilities |

## Pre-Requisites

1. The Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all enabled Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies and IEEE 1905 TLV validation utilities are installed.

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Messages Validated | Topology Query (`0x0002`) and Topology Response (`0x0003`) |
| Recovery Trigger | Restart `em_agent` on all Extenders |
| Service Recovery Timeout | 60 seconds |
| Topology Propagation Observation Period | 60 seconds after service recovery |
| Maximum Query-to-Response Interval | 1 second |
| Topology Query Mandatory TLVs | Multi-AP Profile, End of Message |
| Topology Response Mandatory TLVs | Device Information, AP Operational BSS, Multi-AP Profile, BSS Configuration Report, End of Message |
| Network Topology | Controller and Extenders in a hybrid EasyMesh topology |

### TLV Validation Criteria

| Message | TLV | Cardinality | Length and value validation |
|---------|-----|-------------|-----------------------------|
| Topology Query | Multi-AP Profile (`0xB3`) | Exactly one | Length is 1 and the profile value is `0x01`, `0x02`, or `0x03`. |
| Topology Query | End of Message (`0x00`) | Exactly one, final TLV | Length is 0; any bytes after it must be zero-valued padding. |
| Topology Query | Any other TLV | Not allowed | Any occurrence fails validation. |
| Topology Response | Device Information | Exactly one | TLV length and device-entry structure are valid. |
| Topology Response | AP Operational BSS | Exactly one | TLV length and BSS-entry structure are valid. |
| Topology Response | Multi-AP Profile (`0xB3`) | Exactly one | Length is 1 and the profile value is `0x01`, `0x02`, or `0x03`. |
| Topology Response | BSS Configuration Report | Exactly one | TLV length and BSS configuration structure are valid. |
| Topology Response | Device Bridging Capability, Non-1905 Neighbor Device List, or 1905 Neighbor Device | Zero or more | Each occurrence has a valid TLV length and complete record structure. |
| Topology Response | TID-to-Link Mapping Policy | Zero or more | A non-empty value is required; deeper field validation is not performed. |
| Topology Response | Supported Service or Associated Clients | Zero or one | Each occurrence has a valid length and value structure. |
| Topology Response | Backhaul STA Radio Capabilities | Zero or one | Length and reserved capability flags are validated. |
| Topology Response | Agent AP MLD Configuration, Associated STA MLD Configuration, or Backhaul STA MLD Configuration | Zero or one | A non-empty value is required; deeper field validation is not performed. |
| Topology Response | End of Message (`0x00`) | Exactly one, final TLV | Length is 0; any bytes after it must be zero-valued padding. |
| Topology Response | Any other TLV | Not allowed | Any occurrence fails validation. |

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | The Controller AL MAC and every enabled Extender AL MAC are available. |
| 2 | N/A | Identify the configured `em_agent` service and record core dump baselines. | The service is configured and baselines are recorded. |
| 3 | N/A | Restart `em_agent` on all Extenders. | Every service restart completes successfully. |
| 4 | Start the IEEE 1905 capture. | N/A | Capture starts successfully on the Controller. |
| 5 | N/A | Verify `em_agent` recovery on all Extenders. | The service is active on every Extender. |
| 6 | Capture topology traffic for 60 seconds after service recovery. | Remain operational. | The complete topology propagation period is captured. |
| 7 | Stop and download the IEEE 1905 capture. | N/A | The capture is stopped and downloaded successfully. |
| 8 | N/A | Check all Extenders for new core dumps. | No new core dumps are found. |
| 9 | Extract Topology Query and Response details from the capture. | N/A | Query and Response message counts are reported. |
| 10 | Validate every Topology Query for mandatory TLVs, cardinality, lengths, values, allowed TLVs, and final End-of-Message termination. | N/A | Every captured Topology Query passes the defined TLV checks. |
| 11 | Validate every Topology Response for mandatory and allowed TLVs, cardinality, lengths, values, and final End-of-Message termination. | N/A | Every captured Topology Response passes the defined TLV checks. |

---

# Test Case 7: EM_TopologyResponse_1905NeighborDeviceTLV_Validation

## Objective

Verify that all captured Topology Responses contain valid 1905 Neighbor Device
TLVs with known Controller and Extender AL MAC addresses, triggered by a
randomly selected leaf Extender reboot.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Recovery Target | One randomly chosen leaf Extender |
| Packet Analyzer | IEEE 1905 TLV parser |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Message Validated | Topology Response (`0x0003`) |
| Recovery Trigger | Reboot of one randomly chosen leaf Extender |
| TLV Under Test | 1905 Neighbor Device TLV (`0x07`) |
| Topology Propagation Observation Period | 60 seconds after recovery |
| Network Topology | Controller and Extenders in an active EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | The Controller AL MAC and all Extender AL MACs are available. |
| 2 | N/A | Select a leaf Extender for reboot. | A leaf Extender is selected successfully. |
| 3 | Start the IEEE1905 capture. | Remain operational. | The capture starts before the target Extender reboot. |
| 4 | Keep the capture active. | Reboot and recover the selected leaf Extender through the recovery API. | The selected leaf Extender recovers successfully. |
| 5 | Capture topology traffic for 60 seconds after recovery. | Remain operational. | The complete recovery propagation period is captured. |
| 6 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 7 | Verify that Topology Query and Topology Response CMDUs are present in the capture. | N/A | At least one Query and one Response CMDU are present. |
| 8 | Validate each 1905 Neighbor Device TLV separately against its responder-specific expected neighbor set. | N/A | Each Response contains all expected neighbor AL MACs. |
| 9 | Stop any active capture during cleanup. | N/A | No capture remains active after the test. |

---

# Test Case 8: EM_TopologyResponse_1905NeighborDevice_TLV_PostExtenderRemoval

## Objective

Verify that, after the target Extender is powered off and the remaining
Extenders refresh the topology, each 1905 Neighbor Device TLV matches the
expected neighbors of its responder. The aggregate topology
must exclude the unavailable target Extender. The Controller may continue
sending Queries to the target's previously discovered or cached AL MAC after
power-off; the target must not originate a Response.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | At least two EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Power Control | Configured Extender power controller |
| Packet Analyzer | IEEE 1905 TLV parser |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.
5. Power-control ports are configured for all Extenders.
6. The Extender `em_agent` service is configured and can be restarted and verified.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Message Validated | Topology Response (`0x0003`) |
| Topology Change | Remove one randomly chosen target Extender |
| Refresh Trigger | `em_agent` restart on all remaining Extenders |
| TLV Under Test | 1905 Neighbor Device TLV (`0x07`) |
| Topology Propagation Observation Period | 60 seconds after service recovery |
| Network Topology | Controller and at least two Extenders |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | The Controller AL MAC, at least two Extender AL MACs, and all required identifiers are available. |
| 2 | N/A | Identify the target Extender for removal. | The target Extender and at least one remaining Extender are identified. |
| 3 | N/A | Power off the target Extender. | The target Extender becomes unavailable. Any subsequent Query sent to its previously discovered or cached AL MAC may remain unanswered and must not be interpreted as evidence that the target is still active. |
| 4 | Start the IEEE1905 capture. | Keep the target Extender unavailable. | Capture starts before the topology refresh trigger. |
| 5 | Keep the capture active. | Restart `em_agent` on all remaining Extenders. | Every service restart completes successfully. |
| 6 | Continue capturing. | Verify `em_agent` recovery on all remaining Extenders. | The service is active on every remaining Extender. |
| 7 | Capture topology traffic for 60 seconds after service recovery. | Keep the target Extender unavailable. | The complete topology propagation period is captured. |
| 8 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Validate Query/Response presence for the Controller and each remaining Extender after that Extender's first post-recovery Topology Discovery. | N/A | Each expected remaining Extender has at least one matching post-Discovery Topology Response before Neighbor Device TLV validation begins. Queries addressed to the powered-off target, or sent before a remaining Extender's Discovery boundary, are not treated as failures solely because they have no Response. |
| 10 | Validate each 1905 Neighbor Device TLV against the expected neighbor set for its responder. | N/A | Every applicable TLV contains the expected neighbors. |
| 11 | Aggregate the validated neighbor entries across all applicable Responses and compare them with the active topology. | N/A | The Controller and all remaining Extender AL MACs are represented in the aggregate topology, while the removed target Extender AL MAC is absent from the applicable aggregate entries. Queries addressed to the removed target are permitted, but no Response originates from its AL MAC. |
| 12 | N/A | Restore power to the removed Extender. | Power is restored even if validation fails. |

---

# Test Case 9: EM_TopologyResponse_1905NeighborDeviceTLV_Sequential_ExtenderAddition

## Objective

Verify that, after each sequential addition, each 1905 Neighbor Device TLV
matches the expected neighbors of its responder, and that
the aggregate validated entries reflect the cumulative active topology.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Network Topology Type | Hybrid EasyMesh topology |
| Power Control | Configured Extender power controller |
| Packet Analyzer | IEEE 1905 TLV parser |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. The capture interface, IEEE 1905 filter, remote capture directory, and local capture directory are configured.
4. Packet analyzer dependencies are installed.
5. Power-control ports are configured for all Extenders.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| IEEE 1905 Message Validated | Topology Response (`0x0003`) |
| Initial Topology State | All Extenders powered off |
| Topology Change | Add one Extender at a time |
| Capture Method | One independent capture per Extender addition |
| TLV Under Test | 1905 Neighbor Device TLV (`0x07`) |
| Topology Propagation Observation Period | 60 seconds per addition |
| Network Topology | Controller and  Extenders added sequentially |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | The Controller AL MAC, at least one Extender AL MAC, and all required identifiers are available. |
| 2 | N/A | Power off all Extenders. | All Extenders are unavailable before sequential addition starts. |
| 3 | N/A | Select the next Extender to add and record its expected AL MAC and power-control port. | The target Extender for the current addition cycle is identified and its expected identifiers are available. |
| 4 | Start a new IEEE1905 capture for the current Extender. | Keep all not-yet-added Extenders powered off. | A separate capture starts before each addition. |
| 5 | Keep the capture active. | Power on the target Extender. | The target Extender begins its startup sequence. |
| 6 | Continue capturing. | Verify the `em_agent` service on the powered-on Extender. | The newly added Extender becomes operational. |
| 7 | Capture topology traffic for 60 seconds after service recovery. | Keep previously added Extenders operational. | The topology propagation period for this addition is captured. |
| 8 | Stop and download the current IEEE1905 capture. | N/A | The current addition capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Validate Query/Response presence for the Controller and each Extender currently powered on after that Extender's first post-recovery Topology Discovery. | N/A | Each expected powered-on Extender has at least one matching post-Discovery Topology Response before Neighbor Device TLV validation begins. Queries before an Extender's Discovery boundary are not treated as failures. |
| 10 | Validate each 1905 Neighbor Device TLV against the expected neighbor set for its responder. | N/A | Every applicable TLV contains the expected neighbors. |
| 11 | Aggregate the validated neighbor entries across the current capture and compare them with the cumulative active topology. | N/A | The Controller and every Extender powered on so far are represented in the aggregate topology. |
| 12 | Repeat Steps 3-11 for each remaining Extender. | Select and add one Extender per cycle. | Each addition produces valid Neighbor Device TLVs and an aggregate topology containing all devices active in that cycle. |
| 13 | N/A | Restore power to every Extender during cleanup. | All configured Extenders are powered on when the test exits. |

---
