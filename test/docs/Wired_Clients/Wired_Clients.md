# Test Case 1: EM_WiredClient_Association_Discovery

## Objective

Verify that every enabled wired LAN client is detected, obtains a valid IPv4
address, and appears in the expected EasyMesh network topology.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients attached through Ethernet |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Controller and enabled Extenders are onboarded and reachable.
2. Each wired client is physically connected to the intended mesh device.
3. Controller LAN and Extender LAN interfaces are operational.
4. Wired LAN clients are enabled in `infra.yaml`.
5. DHCP service is operational.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Wired Client Configuration | `*_lan_client_*` entries in `infra.yaml` |
| Data Interface | `data_iface` configured for each LAN client |
| LAN Bridge FDB | Collect learned MAC-to-port entries for the configured LAN bridge; map ports to interfaces |
| Addressing | DHCP |
| Validation Scope | Controller and every enabled Extender |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Wired Client | Expected Result |
|-------------|------------|-----------|--------------|-----------------|
| 1 | Verify LAN bridge and DHCP service are active. | Verify LAN interfaces are active. | Verify Ethernet link is UP. | LAN service is available and the cable link is established. |
| 2 | Enumerate enabled wired clients. | Map each client to its owning Extender or Controller. | Release and renew DHCP lease. | Each wired client receives an address from the expected subnet. |
| 3 | Read the LAN bridge FDB and record the learned port. | Read the LAN bridge FDB and record the learned port. | Report its MAC address. | The client MAC is learned on the client-facing port of its directly attached mesh device; upstream FDB entries may show the MAC on a mesh backhaul port. |
| 4 | Validate topology and LAN forwarding state. | Validate the client-facing LAN interface. | Ping the Controller bridge gateway. | Gateway and LAN connectivity are reachable. |

---

# Test Case 2: EM_WiredClient_MAC_Association

## Objective

Verify that a wired client's MAC address is associated with the correct
Controller or Extender owning the physical Ethernet link.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients with configured MAC addresses |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Test Case 1 passes.
2. Wired client MAC addresses are configured in `infra.yaml`.
3. The LAN bridge FDB is accessible on the Controller and Extenders, and learned ports can be mapped to LAN or mesh backhaul interfaces.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Measured Metric | Wired client MAC-to-device ownership mapping |
| Pass Condition | Each client MAC is learned on the client-facing port of its physical owner; upstream entries on mesh backhaul ports are allowed |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extenders | Wired Client | Expected Result |
|-------------|------------|-----------|--------------|-----------------|
| 1 | Capture the LAN bridge FDB and map learned ports to interfaces. | Capture the LAN bridge FDB and map learned ports to interfaces. | Remain connected. | FDB entries and their learned ports are collected successfully. |
| 2 | Match configured wired client MACs. | Match configured wired client MACs. | N/A | Every configured client MAC is found. |
| 3 | Compare each MAC's learned port with the physical topology. | Report the client-facing LAN interface for each locally attached client. | N/A | Each MAC is learned on the client-facing port of its expected owner; copies learned on upstream mesh backhaul ports are permitted. |
| 4 | Repeat after cable reconnect. | Repeat after cable reconnect. | Disconnect and reconnect Ethernet. | Ownership is restored without stale or duplicate mappings. |

---

# Test Case 3: EM_WiredClient_IP_Connectivity

## Objective

Verify wired clients can reach the Controller gateway, a remote LAN peer,
and the WAN according to testbed network policy.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients with valid DHCP addresses |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Wired clients have DHCP addresses.
2. Controller WAN connectivity is operational.
3. A valid remote LAN peer or WAN target is configured.
4. ICMP and required test traffic are permitted.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Ping Targets | Controller bridge gateway, LAN peer, WAN target |
| Packet Count | 10 or configured stability count |
| Acceptable Packet Loss | 0% |

---

## Test Procedure and Expected Results

| Step Number | Controller | Wired Client | Expected Result |
|-------------|------------|--------------|-----------------|
| 1 | Record bridge gateway IP. | Verify route and default gateway. | Client routing information is valid. |
| 2 | Monitor gateway availability. | Ping Controller bridge gateway. | Gateway replies with 0% packet loss. |
| 3 | Allow LAN forwarding. | Ping a wired or wireless peer across the mesh. | Peer is reachable across the LAN or mesh. |
| 4 | Allow WAN forwarding. | Ping configured WAN target. | Internet or WAN target is reachable when configured. |

---

# Test Case 4: EM_WiredClient_Traffic_Throughput

## Objective

Verify that wired clients can sustain TCP and UDP traffic through the
Controller or Extender path.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller or Server | TCP/UDP traffic server and EasyMesh Controller |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients used as traffic endpoints |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. IP connectivity passes.
2. `iperf3` is available on the wired client and server.
3. Firewall rules permit the configured test ports.
4. Minimum throughput, maximum UDP packet-loss, and maximum UDP jitter thresholds are defined for the test environment.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Protocols | TCP and UDP |
| Traffic Direction | Upstream and downstream |
| Measurement Tool | `iperf3` |
| Minimum Throughput | Configured minimum in Mbit/s |
| Maximum UDP Packet Loss | Configured maximum in % |
| Maximum UDP Jitter | Configured maximum in ms |
| Pass Condition | No iperf error; throughput meets the configured minimum; UDP packet loss and jitter do not exceed their configured maxima |

---

## Test Procedure and Expected Results

| Step Number | Controller or Server | Wired Client | Expected Result |
|-------------|----------------------|--------------|-----------------|
| 1 | Start TCP server. | Run TCP upstream test. | Client traffic reaches the server and throughput is reported. |
| 2 | Start TCP server. | Run TCP downstream test. | Server traffic reaches the wired client and throughput is reported. |
| 3 | Start UDP server. | Run UDP upstream test. | Throughput is at or above the configured minimum (Mbit/s), packet loss is at or below the configured maximum (%), and jitter is at or below the configured maximum (ms). |
| 4 | Start UDP server. | Run UDP downstream test. | Throughput is at or above the configured minimum (Mbit/s), packet loss is at or below the configured maximum (%), and jitter is at or below the configured maximum (ms). |

---

# Test Case 5: EM_WiredClient_Connection_Stability

## Objective

Verify wired client MAC ownership, IP address, gateway reachability, and LAN
connectivity remain stable over the configured endurance period.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients under observation |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Wired client discovery and traffic tests pass.
2. Stability duration and polling interval are configured.
3. Controllers and Extenders remain online.
4. Ping or traffic monitoring is available.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Test Duration | Configured endurance duration |
| Poll Interval | Configured stability polling interval |
| Measured Metrics | Client MAC owner, DHCP address, gateway ping, packet loss |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extender | Wired Client | Expected Result |
|-------------|------------|----------|--------------|-----------------|
| 1 | Capture baseline client MAC and IP ownership. | Capture baseline LAN interface state. | Capture baseline IP, gateway route, and ping result. | Baseline values are valid and stable. |
| 2 | Poll every configured interval. | Poll its LAN bridge state. | Ping the gateway and configured peer at every interval. | Client remains associated and gateway reachability is maintained. |
| 3 | Compare final ownership and IP state with baseline. | Compare final MAC and LAN state. | Record final route and ping result. | IP and ownership remain correct with no packet loss. |

---

# Test Case 6: EM_WiredClient_Recovery

## Objective

Verify that wired clients recover after Ethernet link reset, DHCP renewal,
Extender reboot, or Controller reboot.

## Test Type

**Positive**

---

## Test Environment

| Component | Description |
|-----------|-------------|
| Controller | EasyMesh Controller and LAN gateway |
| Extenders | Enabled EasyMesh Agents |
| Wired Clients | LAN clients used for recovery validation |
| Network Topology | Controller and enabled Extenders in an active EasyMesh topology |

---

## Pre-Requisites

1. Wired client configuration and ownership are recorded.
2. Controller and Extenders are reachable.
3. Recovery KPI limits and the polling interval are configured.
4. A successful baseline ping is established.

---

## Test Configuration

| Parameter | Value |
|-----------|-------|
| Recovery Events | Ethernet disconnect/reconnect, DHCP renewal, Extender reboot, Controller reboot |
| Measured Metrics | Recovery time, MAC ownership, IP address, ping response |
| Recovery Timer Start | Record a monotonic timestamp immediately before cable reconnection, the DHCP renewal command, or the Extender/Controller reboot command |
| Recovery Timer End | Record a monotonic timestamp at the first successful reply to a wired client's Controller gateway ping |
| Recovery Polling Interval | Configured interval in seconds |
| Recovery Polling | Ping the Controller gateway at the configured interval until success or the recovery KPI deadline |
| Pass Condition | Gateway ping succeeds within the configured recovery KPI; MAC ownership and IP address are restored |

---

## Test Procedure and Expected Results

| Step Number | Controller | Extender | Wired Client | Expected Result |
|-------------|------------|----------|--------------|-----------------|
| 1 | Record baseline topology and client reachability. | Record baseline LAN link and bridge state. | Record IP address and MAC address. | Recovery baseline is complete. |
| 2 | Immediately before the action, record the monotonic start time; reboot or reset the target mesh device, or initiate DHCP renewal. | Re-establish services and LAN forwarding. | For an Ethernet reset, disconnect the cable, then record the monotonic start time immediately before reconnecting it; record the start time immediately before DHCP renewal if requested. | The recovery action is initiated and its start time is recorded. |
| 3 | Monitor client MAC ownership and address restoration. | Monitor LAN link and forwarding state. | Ping the Controller gateway at each configured polling interval until a reply is received or the KPI deadline expires. | Record the first successful ping time; fail the test if no reply is received by the KPI deadline. |
| 4 | Compare recovered state with baseline. | Compare bridge state and ownership. | Report final IP and reachability. | MAC/IP ownership is restored and gateway is reachable. |

---
