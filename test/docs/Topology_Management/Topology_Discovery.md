# Test Case 1: EM_TopologyDiscovery_AfterExtenderReboots

## Objective

Verify that all EasyMesh Extenders recover after concurrent reboot and resume
periodic IEEE 1905 Topology Discovery after recovery.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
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
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |
| Network Topology | Controller and 3 Extenders in an active EasyMesh Hybrid topology |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | N/A | Discover enabled Extenders and collect AL MAC addresses for all devices. | At least one Extender is found and every enabled device has a valid AL MAC address. |
| 2 | N/A | Reboot all enabled Extenders concurrently. | All reboot commands complete successfully. |
| 3 | N/A | Wait for reboot sessions to close, then recover all Extenders concurrently. | Every Extender reconnects and recovers successfully. |
| 4 | Start IEEE1905 capture after all Extenders recover. | N/A | The IEEE1905 capture starts successfully. |
| 5 | Capture IEEE 1905 traffic for 4 minutes. | Remain operational after recovery. | The complete observation period is captured. |
| 6 | Stop and download the IEEE1905 capture. | N/A | The IEEE1905 capture is downloaded successfully for analysis. |
| 7 | Extract Topology Discovery packets and validate packet counts and intervals using the stored AL MACs. | N/A | The Controller and every Extender send Topology Discovery packets within the configured interval. |
| 8 | N/A | N/A | Any running capture is stopped during cleanup, and Extender recovery failures cause the test to fail. |

---

# Test Case 2: EM_TopologyDiscovery_AfterRandomExtenderReboot

## Objective

Verify that peer devices continue periodic Topology Discovery while one
randomly selected leaf Extender is rebooting and recovering.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded with active EasyMesh backhaul connections.
2. The Controller and all Extenders are reachable over SSH.
3. A leaf Extender can be identified from the active parent relationships.
4. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Recovery Target | One randomly selected leaf Extender |
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover Extenders and collect their AL MAC addresses. | All enabled devices have valid identifiers. |
| 2 | N/A | Resolve parent relationships and select a leaf Extender at random. | A valid leaf is selected and all other devices become the expected active-device set. |
| 3 | Start the recovery timer and IEEE1905 capture. | Reboot the selected Extender. | The reboot command succeeds and capture covers the recovery period. |
| 4 | Keep the capture running for 4 minutes. | Wait for reboot transition and recover the selected Extender in parallel. | The selected Extender recovers successfully. |
| 5 | Stop and download the IEEE1905 capture. | N/A | The IEEE1905 capture from the reboot period is downloaded successfully. |
| 6 | Extract Topology Discovery packets and validate all devices except the rebooted Extender. | N/A | The Controller and every non-rebooted Extender send Topology Discovery packets at valid intervals while the rebooted Extender recovers. |
| 7 | N/A | Join the recovery worker and clean up the capture. | No recovery thread or capture remains active. |

---

# Test Case 3: EM_TopologyDiscovery_AfterIEEE1905ServiceRestart

## Objective

Verify that restarting the IEEE 1905 services on the Controller and all
Extenders does not prevent devices from resuming periodic Topology Discovery.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded and reachable over SSH.
2. The configured IEEE 1905 Controller and Agent service names are available.
3. Capture, packet analyzer, and service verification dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Services | Controller: `ieee1905_em_ctrl`; Extender: `ieee1905_em_agent` |
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Identify IEEE 1905 Controller services and record the core-dump baseline. | Identify IEEE 1905 Agent services and record the core-dump baseline. | Required services and AL MAC addresses are available. |
| 2 | Restart every configured IEEE 1905 Controller service. | N/A | Every Controller service restart succeeds. |
| 3 | Verify Controller services after the recovery delay and check SSH reachability. | N/A | All Controller services are active and the Controller is reachable. |
| 4 | N/A | Restart every configured IEEE 1905 Agent service. | Every Extender service restart succeeds. |
| 5 | N/A | Verify services in parallel and check SSH reachability. | All Extender services are active and every Extender is reachable. |
| 6 | Check for new core dumps against the recorded baseline. | Check for new core dumps against the recorded baseline. | No new core dumps are found on any device. |
| 7 | Start the IEEE1905 capture and record traffic for 4 minutes. | Remain operational. | A complete capture period is recorded. |
| 8 | Stop and download the IEEE1905 capture; extract and validate Topology Discovery packets. | N/A | The Controller and every Extender send packets at valid intervals. |
| 9 | N/A | N/A | Any active capture is stopped during cleanup. |

---

# Test Case 4: EM_TopologyDiscovery_AllExtender_IEEE1905Disabled

## Objective

Verify that Extenders send no Topology Discovery packets when all Extender
IEEE 1905 Agent services are stopped, while the Controller continues sending
discovery packets.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded and reachable over SSH.
2. The Extender IEEE 1905 Agent service can be stopped and started.
3. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Service Under Test | Extender `ieee1905_em_agent` |
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | N/A | Discover Extenders, collect AL MAC addresses, and record core-dump baselines. | At least one Extender and valid identifiers are found. |
| 2 | N/A | Stop `ieee1905_em_agent` on every enabled Extender. | All stop commands succeed. |
| 3 | N/A | Verify every Extender service is inactive. | All targeted services are confirmed inactive. |
| 4 | N/A | Check for new Extender core dumps. | No new core dumps are found. |
| 5 | Start the IEEE1905 capture and record traffic for 4 minutes. | Keep all Agent services stopped. | A complete capture is collected. |
| 6 | Extract Topology Discovery packets and count packets from each Extender AL MAC. | N/A | No Extender sends a Topology Discovery packet. |
| 7 | Validate Topology Discovery packets using the Controller AL MAC. | N/A | The Controller sends Topology Discovery packets at the 60-second interval. |
| 8 | N/A | Start and verify the Agent service on every Extender. | All Extender services are restored and active. |

---

# Test Case 5: EM_TopologyDiscovery_ExtenderIsolationResilience

## Objective

Verify that the Controller and all non-isolated Extenders continue Topology
Discovery when the IEEE 1905 Agent service on one Extender is stopped.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded and reachable over SSH.
2. The Extender IEEE 1905 Agent service can be stopped and restored.
3. Packet analyzer dependencies are installed.
4. The isolation target is selected from leaf Extenders so child mesh devices
   are not intentionally disconnected.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Isolation Target | One randomly selected leaf Extender |
| Service Under Test | Selected Extender `ieee1905_em_agent` |
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC address. | Discover Extenders and collect their AL MAC addresses. | All required identifiers are available. |
| 2 | N/A | Select one leaf Extender for isolation and define all other devices as active. | Exactly one leaf Extender is isolated and the selected device is logged. |
| 3 | N/A | Stop and verify the selected Extender's `ieee1905_em_agent` service. | The selected service is confirmed inactive. |
| 4 | N/A | Check the isolated Extender for new core dumps. | No new core dump is found. |
| 5 | Start the IEEE1905 capture and record traffic for 4 minutes. | Keep the selected service stopped; keep all other Extenders active. | A complete capture is collected. |
| 6 | Extract Topology Discovery packets using the isolated Extender AL MAC. | N/A | The isolated Extender sends no Topology Discovery packets. |
| 7 | Validate Topology Discovery packets from the active devices. | The non-isolated Extenders remain operational and transmit packets. | The Controller and every non-isolated Extender send Topology Discovery packets at the 60-second interval. |
| 8 | N/A | Restore and verify the isolated service. | The isolated Extender's IEEE 1905 Agent is active after cleanup. |

---

# Test Case 6: EM_TopologyDiscovery_ControllerIsolationResilience

## Objective

Verify that Extenders continue sending Topology Discovery packets when the
Controller's IEEE 1905 Controller service is stopped, and that the Controller
sends no discovery packets during isolation.

## Test Type

**Negative**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
| Packet Analyzer | IEEE 1905 packet analysis tool |

---

## Pre-Requisites

1. Controller and all Extenders are onboarded and reachable over SSH.
2. The Controller IEEE 1905 Controller service can be stopped and restored.
3. Packet analyzer dependencies are installed.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Service Under Test | Controller `ieee1905_em_ctrl` |
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Collect the Controller AL MAC and service name. | Discover Extenders and collect their AL MAC addresses. | All required identifiers are available. |
| 2 | Stop and verify `ieee1905_em_ctrl`. | N/A | The Controller service is confirmed inactive. |
| 3 | Check the Controller for new core dumps. | N/A | No new Controller core dump is found. |
| 4 | N/A | Start one IEEE 1905 capture on each Extender and record traffic for 4 minutes. | Every Extender capture starts and records the complete observation period. |
| 5 | N/A | Stop and download the IEEE1905 capture from every Extender. | All Extender IEEE1905 captures are downloaded and parseable. |
| 6 | N/A | Validate each Extender's own capture using its AL MAC. | Every Extender sends Topology Discovery packets at valid intervals. |
| 7 | Analyze the IEEE1905 captures from all Extenders. | N/A | No Topology Discovery packet contains the Controller AL MAC while the Controller service is stopped. |
| 8 | Restore and verify `ieee1905_em_ctrl`, then check and restore `em_ctrl` if needed. | N/A | Both Controller services are confirmed active after cleanup. |

---

# Test Case 7: EM_TopologyDiscovery_AfterControllerReboot

## Objective

Verify that the Controller and all EasyMesh Extenders recover after a
Controller reboot and resume periodic IEEE 1905 Topology Discovery after
recovery.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller |
| Extenders | 3 EasyMesh Agents |
| Network Topology Type | Hybrid Topology |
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
| IEEE 1905 Message Validated | Topology Discovery |
| Topology Discovery Interval | 60 seconds |
| Observation Period | 4 minutes |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Expected Result |
|-------------|------------|-----------|-----------------|
| 1 | Identify the Controller and collect its AL MAC address. | Discover enabled Extenders and collect their AL MAC addresses. | At least one Extender is found and all devices have valid identifiers. |
| 2 | Record one monotonic recovery start time and reboot the Controller through the CLI. | N/A | The reboot command completes and the shared recovery window starts. |
| 3 | Wait for the reboot transition and recover the Controller. | N/A | Controller SSH connectivity and required services recover successfully. |
| 4 | N/A | Recover all Extenders concurrently after Controller recovery. | Every Extender is reachable and recovers successfully. |
| 5 | Start the IEEE1905 capture after all devices are reachable. | Remain operational. | The capture starts successfully. |
| 6 | Capture IEEE 1905 traffic for 4 minutes. | Remain operational. | The complete observation period is captured. |
| 7 | Stop and download the IEEE1905 capture. | N/A | The IEEE1905 capture is downloaded successfully. |
| 8 | Extract and validate Topology Discovery packets using all stored AL MACs. | N/A | The Controller and every Extender send packets at valid intervals. |
| 9 | N/A | N/A | Any running capture is stopped during cleanup, and Extender recovery failures cause the test to fail. |
