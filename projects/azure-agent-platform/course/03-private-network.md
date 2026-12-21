# Lesson 03: The private network

**Goal:** understand the VNet, its two subnets and the internal-only Container Apps environment, and check them in code.
**Lab file:** `labs/lab-03-network/start/network.py`
**Time:** about 1 hour

## 1. Learn
A **VNet** is your own private network in Azure. Ours is `10.60.0.0/24` (256 addresses). It has two **subnets**:

| Subnet | Range | Size | Used for |
| --- | --- | --- | --- |
| `snet-apps` | `10.60.0.0/27` | 32 addresses | The Container Apps environment. Must be **delegated** to `Microsoft.App/environments` |
| `snet-private-endpoints` | `10.60.0.32/28` | 16 addresses | Private endpoints (the private door into Key Vault) |

- **/27** means the first 27 bits are fixed, so 32 addresses. A workload-profiles environment needs /27 or bigger.
- **Delegated** means "only this Azure service may put things here". The apps subnet is given to Container Apps. The endpoints subnet must **not** be delegated.
- `10.x.x.x` is a **private range**. It is never routed on the internet.

The **Container Apps environment** sits in `snet-apps` with `--internal-only true`. It gets a private IP only. Apps inside can still go **out** to the internet (downloads, AI APIs), but nothing comes **in**.

```mermaid
flowchart LR
  I((Internet)) -. no way in .-> ENV
  subgraph VNET["vnet-agent-platform 10.60.0.0/24"]
    subgraph S1["snet-apps /27 (delegated)"]
      ENV[Environment<br/>internal only]
    end
    subgraph S2["snet-private-endpoints /28"]
      PE[Key Vault endpoint]
    end
  end
  ENV --> PE
  ENV -- outbound OK --> I
```

Here is the network part of `scripts/platform-up.sh`. Each step runs only if the part is missing:
```bash
az network vnet create -g "$RG" -n "$VNET" -l "$LOCATION" --address-prefixes "$VNET_RANGE"
az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n "$SUBNET_APPS" --address-prefixes "$SUBNET_APPS_RANGE" --delegations Microsoft.App/environments
az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n "$SUBNET_PE" --address-prefixes "$SUBNET_PE_RANGE"
```

## 2. Build
Open `labs/lab-03-network/start/network.py`. The helpers are done. You write `check_vnet` (rules NET-1 to NET-5) and `check_environment` (NET-6 to NET-8).

A start for `check_vnet`:
```python
out = []
ranges = [_network(str(p)) for p in (vnet.get("addressSpace") or {}).get("addressPrefixes") or []]
good_ranges = [r for r in ranges if r is not None]
out.append(result(AREA, "NET-1", "VNet uses private address ranges only",
                  bool(ranges) and len(good_ranges) == len(ranges) and all(r.is_private for r in good_ranges)))
subnets = {str(s.get("name")): s for s in vnet.get("subnets") or []}
apps = subnets.get(SUBNET_APPS)
apps_net = _network(_prefix(apps)) if apps else None
out.append(result(AREA, "NET-2", "apps subnet is /27 or bigger", apps_net is not None and apps_net.prefixlen <= 27))
```
Keep going for NET-3 to NET-5. For NET-5, `a.subnet_of(b)` and `a.overlaps(b)` from Python's `ipaddress` do the hard work.

For `check_environment`, read `env["properties"]["vnetConfiguration"]["internal"]`. Use `is True`. A missing value must **fail**.

## 3. Test
```bash
python -m pytest labs/lab-03-network -q
```

## 4. Attack
These are the mistakes a tired engineer makes. Each one is a test:
- A public range like `20.60.0.0/24` (NET-1)
- A /28 apps subnet: the environment will not deploy (NET-2)
- A forgotten delegation (NET-3)
- Two subnets that overlap (NET-5)
- `--internal-only` left out, so the environment gets a public IP (NET-6)

Try one yourself:
```bash
python -c "from agent_platform.network import check_environment as c; print([f.status for f in c({'properties': {}})])"
```
All three fail: missing settings are never trusted.

## 5. Secure it
- **Why it works:** with no public IP, there is no address to attack. Rule NET-6 proves it from Azure's own data.
- **Where it is weak:** outbound is open. A hacked app could send data out. Later step: a NAT gateway or Azure Firewall with an allow-list of hosts.
- **Internal is set once:** an environment cannot be changed from public to internal later. `platform-up.sh` checks this and stops if it is wrong.

## 6. FDE angle
At a customer, the network team owns IP ranges. Ask for a /27 (or bigger) delegated subnet and a small subnet for private endpoints. Bring this table. A clear, small request gets approved faster.

## 7. Quick check
1. How many addresses are in a /27, and why does it matter here?
2. What does "delegated to Microsoft.App/environments" mean?
3. The environment is internal. Can the app still download packages?

<details><summary>Answers</summary>

1. 32. A workload-profiles Container Apps environment needs at least a /27.
2. Only the Container Apps service may use that subnet.
3. Yes. Internal stops traffic coming in. Outbound internet is allowed on purpose (ADR 0002).
</details>
