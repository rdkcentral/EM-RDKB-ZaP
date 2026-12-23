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
| Network Topology Type | Active EasyMesh topology |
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
| Network Topology | Controller and  Extenders in an active EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | All required devices and AL MAC addresses are available. |
| 2 | Record the current Controller boot identifier. | N/A | A valid pre-reboot boot identifier is stored. |
| 3 | Issue the Controller reboot command. | N/A | The reboot command completes and the Controller begins rebooting. |
| 4 | Recover the Controller after the reboot transition. | N/A | The Controller becomes reachable and recovers successfully. |
| 5 | Start the IEEE1905 capture. | N/A | Capture starts successfully on the Controller. |
| 6 | Keep the capture active. | Recover all enabled Extenders concurrently. | Every Extender becomes reachable and recovers successfully. |
| 7 | Capture topology traffic for 60 seconds after recovery. | Remain operational. | The complete topology propagation period is captured. |
| 8 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Extract Topology Query and Response packets from the capture. | N/A | Topology Query and Response packets are present for each enabled Extender. |
| 10 | Validate Query/Response source and destination AL MACs, Message IDs, reversed MAC direction, matching packets, and packet timestamps for each enabled Extender. | N/A | Each enabled Extender has a matching Response from the intended peer within one second, and no unmatched Response remains. |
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
| Network Topology Type | Active EasyMesh topology |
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
| 2 | Start the IEEE1905 capture. | Remain operational. | Capture starts successfully before any Extender reboots. |
| 3 | Keep the capture active. | Record the current boot identifier for every enabled Extender. | A valid pre-reboot boot identifier is stored for each Extender. |
| 4 | Keep the capture active. | Reboot all enabled Extenders concurrently. | Every reboot command completes successfully. |
| 5 | Continue capturing. | Recover all rebooted Extenders concurrently using their pre-reboot identifiers. | Every Extender reconnects and recovers successfully. |
| 6 | Capture topology traffic for 60 seconds after Extender recovery. | Remain operational after recovery. | The complete topology propagation period is captured. |
| 7 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Extract Query and Response packets for each enabled Extender and validate source/destination AL MACs, Message IDs, reversed MAC direction, matching packets, and packet timestamps. | N/A | Each enabled Extender has a valid Query/Response exchange with the Controller, and every Query receives a matching Response within one second. |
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
| 2 | N/A | Identify the configured `em_agent` service. | A valid service name is returned. |
| 3 | Start the IEEE1905 capture. | Remain operational. | Capture starts before the service restarts. |
| 4 | Keep the capture active. | Restart `em_agent` concurrently on all Extenders. | Every service restart succeeds. |
| 5 | Continue capturing. | Verify `em_agent` recovery concurrently. | The service is active on every Extender. |
| 6 | Capture topology traffic for 60 seconds after service recovery. | Remain operational. | The complete topology propagation period is captured. |
| 7 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Extract Query and Response packets for each enabled Extender and validate source/destination AL MACs, Message IDs, reversed MAC direction, matching packets, and packet timestamps. | N/A | Each enabled Extender has a correctly directed Query/Response exchange, and every Query receives a matching Response within one second. |
| 10 | Stop any active capture during cleanup. | N/A | No capture remains active after the test. |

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
| 2 | N/A | Identify the configured `em_agent` service. | A valid service name is returned. |
| 3 | Start a new IEEE1905 capture for the current cycle. | Remain operational. | A unique capture starts for the cycle. |
| 4 | Keep the cycle capture active. | Restart `em_agent` concurrently on all Extenders. | Every restart succeeds. |
| 5 | Continue capturing. | Verify `em_agent` recovery on all Extenders. | The service is active on every Extender. |
| 6 | Capture topology traffic for 60 seconds after service recovery. | Remain operational. | The full topology propagation period is captured. |
| 7 | Stop and download the current cycle IEEE1905 capture. | N/A | The cycle capture is stopped and downloaded successfully, and the file is retained independently. |
| 9 | Validate Query/Response packet pairing for each enabled Extender, endpoint direction, reversed MAC direction, and packet timestamps. | N/A | Each enabled Extender has a correctly directed matching Response within one second for every restart cycle. |
| 10 | Validate Query Message ID uniqueness. | N/A | Every Query in the cycle uses a unique Message ID. |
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
| Power Control | Configured Extender power controller |
| Packet Analyzer | IEEE 1905 packet analysis tool |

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
| IEEE 1905 Messages Validated | Topology Query and Topology Response |
| Topology Change | Remove one randomly chosen target Extender |
| Recovery Trigger | Concurrent reboot of all remaining Extenders |
| Topology Propagation Observation Period | 60 seconds after recovery |
| Expected Exchange Set | Controller and reachable Extenders only |
| Network Topology | Controller and at least two Extenders |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | All required devices and identifiers are available. |
| 2 | N/A | Select one Extender for removal. | One removal target and at least one remaining Extender are identified. |
| 3 | N/A | Power off the target Extender. | The target Extender becomes unavailable. |
| 4 | Start the IEEE1905 capture. | Keep the target Extender unavailable. | Capture starts before the remaining Extenders reboot. |
| 5 | Keep the capture active. | Record the current boot identifier for every remaining Extender. | A valid pre-reboot identifier is stored for each remaining Extender. |
| 6 | Keep the capture active. | Reboot all remaining Extenders concurrently. | Every reboot command completes successfully. |
| 7 | Continue capturing. | Recover all remaining Extenders concurrently. | Every reachable Extender recovers successfully. |
| 8 | Capture topology traffic for 60 seconds after recovery. | Keep the target Extender unavailable. | The complete topology propagation period is captured. |
| 9 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 10 | Validate Query/Response source and destination AL MACs, Message IDs, reversed MAC direction, matching packets, and packet timestamps for each remaining Extender. | N/A | Each remaining Extender exchanges valid Query/Response messages with the Controller; traffic involving the removed Extender is rejected. |
| 11 | N/A | Restore power to the removed Extender. | Device power is restored even if validation fails. |

---

# Test Case 6: EM_TopologyQueryResponse_TLV_Validation

## Objective

Verify the TLVs in every captured Topology Query and Topology Response for each
 Extender, including TLV types, cardinality, lengths, values, and proper
termination.

## Test Type

**Positive**

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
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
| Packet Trigger | Restart `em_agent` on all enabled Extenders |
| Service Recovery Timeout | 60 seconds |
| Topology Propagation Observation Period | 60 seconds after service recovery |
| Maximum Query-to-Response Interval | 1 second |
| Topology Query Mandatory TLVs | Multi-AP Profile, End of Message |
| Topology Response Mandatory TLVs | Device Information, AP Operational BSS, Multi-AP Profile, BSS Configuration Report, End of Message |

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | The Controller AL MAC and every enabled Extender AL MAC are available. |
| 2 | Start the IEEE 1905 capture. | Remain operational. | Capture starts successfully. |
| 3 | Keep the capture active. | Restart `em_agent` on all enabled Extenders. | Every service restart completes successfully. |
| 4 | Continue capturing. | Verify `em_agent` recovery on all enabled Extenders. | The service is active on every Extender. |
| 5 | Capture topology traffic for 60 seconds after service recovery. | Remain operational. | The complete topology propagation period is captured. |
| 6 | Stop and download the IEEE 1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 7 | Analyze the captured Query/Response exchanges for each enabled Extender, including endpoint direction, Message IDs, matching packets, and response timing. | N/A | Each enabled Extender has a valid Query/Response exchange, and every Query has a matching Response within one second. |
| 8 | Validate every Topology Query for each enabled Extender for mandatory TLVs, cardinality, lengths, values, and final zero-length End-of-Message termination. | N/A | Every Topology Query for each enabled Extender passes the defined TLV checks. |
| 9 | Validate every Topology Response for each enabled Extender for mandatory and allowed TLVs, cardinality, lengths, values, and final zero-length End-of-Message termination. | N/A | Every Topology Response for each enabled Extender passes the defined TLV checks. |

---

# Test Case 7: EM_TopologyResponse_1905NeighborDeviceTLV_Validation

## Objective

Verify that every captured Topology Response contains a 1905 Neighbor Device
TLV listing the Controller and all currently available Extender devices.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
| Recovery Target | One randomly chosen target Extender |
| Service Under Test | Extender `em_agent` |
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
| Recovery Trigger | `em_agent` restart on one randomly chosen target Extender |
| TLV Under Test | 1905 Neighbor Device TLV (`0x07`) |
| Topology Propagation Observation Period | 60 seconds after recovery |
| Network Topology | Controller and Extenders in an active EasyMesh topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover enabled Extenders, collect their AL MAC addresses, and identify the target Extender. | The Controller AL MAC, all Extender AL MACs, and the service-restart target are available. |
| 2 | Start the IEEE1905 capture. | Remain operational. | The capture starts before the target Extender service restart. |
| 3 | Keep the capture active. | Restart `em_agent` on the target Extender. | The service restart completes successfully. |
| 4 | Continue capturing. | Allow the target Extender service to recover. | The target Extender remains reachable after service recovery. |
| 6 | Capture topology traffic for 60 seconds after recovery. | Remain operational. | The complete recovery propagation period is captured. |
| 7 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 8 | Validate the 1905 Neighbor Device TLV in every captured Topology Response. | N/A | Every 1905 Neighbor Device TLV lists the Controller and all currently available Extenders, including the target Extender after service recovery. |
| 9 | Stop any active capture during cleanup. | N/A | No capture remains active after the test. |

---

# Test Case 8: EM_TopologyResponse_1905NeighborDevice_TLV_PostExtenderRemoval

## Objective

Verify that, after the target Extender is powered off and the remaining
Extenders refresh the topology, every 1905 Neighbor Device TLV contains the
Controller and all currently available Extenders, excluding the unavailable
target Extender.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | At least two EasyMesh Agents |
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
| 3 | N/A | Power off the target Extender. | The target Extender becomes unavailable. |
| 4 | Start the IEEE1905 capture. | Keep the target Extender unavailable. | Capture starts before the topology refresh trigger. |
| 5 | Keep the capture active. | Restart `em_agent` on all remaining Extenders. | Every service restart completes successfully. |
| 6 | Continue capturing. | Verify `em_agent` recovery on all remaining Extenders. | The service is active on every remaining Extender. |
| 7 | Capture topology traffic for 60 seconds after service recovery. | Keep the target Extender unavailable. | The complete topology propagation period is captured. |
| 8 | Stop and download the IEEE1905 capture. | N/A | The capture is stopped and downloaded successfully, and the file is available for analysis. |
| 10 | Validate the 1905 Neighbor Device TLV in every captured Topology Response. | N/A | Every 1905 Neighbor Device TLV lists the Controller and all currently available Extenders; the removed target Extender is absent. |
| 11 | Validate the removed Extender AL MAC against every captured Response. | N/A | The Controller and all remaining Extender AL MACs are present, while the removed target Extender AL MAC is absent from every 1905 Neighbor Device TLV. |
| 12 | N/A | Restore power to the removed Extender. | Power is restored even if validation fails. |

---

# Test Case 9: EM_TopologyResponse_1905NeighborDeviceTLV_Sequential_ExtenderAddition

## Objective

Verify that, after each sequential addition, every 1905 Neighbor Device TLV
contains the Controller and all Extenders currently available in the topology.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | EasyMesh Agents |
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
| 3 | N/A | Power off all enabled Extenders. | All Extenders are unavailable before sequential addition starts. |
| 4 | Start a new IEEE1905 capture for the current Extender. | Keep all not-yet-added Extenders powered off. | A separate capture starts before each addition. |
| 5 | Keep the capture active. | Power on the target Extender. | The target Extender begins its startup sequence. |
| 6 | Continue capturing. | Verify the `em_agent` service on the powered-on Extender. | The newly added Extender becomes operational. |
| 7 | Capture topology traffic for 60 seconds after service recovery. | Keep previously added Extenders operational. | The topology propagation period for this addition is captured. |
| 8 | Stop and download the current IEEE1905 capture. | N/A | The current addition capture is stopped and downloaded successfully, and the file is available for analysis. |
| 9 | Validate the 1905 Neighbor Device TLV in every captured Topology Response. | N/A | Every 1905 Neighbor Device TLV lists the Controller and all Extenders currently available in the topology. |
| 10 | Validate the Controller and cumulative powered-on Extender set against every captured Response. | N/A | The Controller and every Extender powered on so far are present in every applicable captured Response. |
| 11 | Repeat Steps 4-10 for each remaining Extender. | Add one Extender per cycle. | Each applicable 1905 Neighbor Device TLV continues to list the Controller and all Extenders currently available after every addition. |
| 12 | N/A | Restore power to every Extender during cleanup. | All configured Extenders are powered on when the test exits. |

---
