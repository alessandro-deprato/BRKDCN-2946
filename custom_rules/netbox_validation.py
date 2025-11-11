import os
import ipaddress
import pynetbox

class Rule:
    id = "546"
    description = "Validate that all routed network subnets exist in NetBox for the given fabric."
    severity = "HIGH"

    # --------------------------
    # Public entrypoint
    # --------------------------
    @classmethod
    def match(cls, data_model):
        errors = []

        # 0) Preconditions: NetBox client + fabric name
        nb, nb_err = cls._netbox_client()
        if nb_err:
            return [nb_err]

        fabric_name = cls.safeget(data_model, ["vxlan", "global", "name"])
        if not fabric_name:
            return ["vxlan.global.name not found: cannot scope NetBox queries to a fabric."]

        scope_mode = os.getenv("NETBOX_FABRIC_SCOPE", "tenant").lower()  # tenant|tag|none
        tag_prefix = os.getenv("NETBOX_FABRIC_TAG_PREFIX", "fabric:")

        # Resolve tenant for tenant-scoped lookups (best effort)
        tenant = None
        if scope_mode == "tenant":
            tenant = cls._get_tenant_by_name(nb, fabric_name)

        # 1) Gather networks (overlay or overlay_services)
        networks = cls._collect_networks(data_model)
        if not networks:
            return ["No networks found under vxlan.overlay.networks or vxlan.overlay_services.networks."]

        # 2) For each L3 network, verify its prefix exists in NetBox under the correct VRF (and scope)
        for net in networks:
            name = net.get("name") or "<unnamed>"
            is_l2_only = net.get("is_l2_only", False)
            if is_l2_only:
                continue  # L2-only networks have no gateway/subnet to check

            gw = net.get("gw_ip_address")
            vrf_name = net.get("vrf_name")
            if not gw or not vrf_name:
                # Skip but report clearly
                if not gw:
                    errors.append(f"[{name}] Missing gw_ip_address; cannot derive subnet.")
                if not vrf_name:
                    errors.append(f"[{name}] Missing vrf_name; cannot scope prefix in NetBox.")
                continue

            # 2a) Derive subnet from gw_ip_address
            try:
                ipi = ipaddress.ip_interface(gw)
                prefix_str = str(ipi.network)
            except ValueError:
                errors.append(f"[{name}] Invalid gw_ip_address '{gw}'. Expected CIDR (e.g., 172.25.100.254/24).")
                continue

            # 2b) Resolve VRF (tenant-scoped if available)
            vrf = cls._get_vrf(nb, vrf_name, tenant)
            if not vrf:
                scope_suffix = f" (tenant='{tenant.name}')" if tenant else ""
                errors.append(f"[{name}] VRF '{vrf_name}' not found in NetBox{scope_suffix}.")
                continue

            # 2c) Find prefix in that VRF
            # Note: NetBox stores tenant on the VRF; prefix->vrf enforces scope.
            pref_list = nb.ipam.prefixes.filter(prefix=prefix_str, vrf_id=vrf.id)
            if not pref_list:
                errors.append(f"[{name}] Prefix {prefix_str} not found in VRF '{vrf_name}'.")
                continue

            # 2d) Optional tag-based fabric scoping
            if scope_mode == "tag":
                required_tag = f"{tag_prefix}{fabric_name}"
                # Accept match if ANY returned prefix has the required tag
                tagged_ok = False
                for p in pref_list:
                    tags = p.tags or []
                    # pynetbox returns list of dicts: [{"name": "...", "slug": "..."}]
                    tag_names = {t.get("name") for t in tags if isinstance(t, dict)}
                    if required_tag in tag_names:
                        tagged_ok = True
                        break
                if not tagged_ok:
                    errors.append(
                        f"[{name}] Prefix {prefix_str} exists in VRF '{vrf_name}' "
                        f"but is missing the fabric tag '{required_tag}'."
                    )

        return errors

    # --------------------------
    # Helpers
    # --------------------------
    @classmethod
    def _netbox_client(cls):
        url = os.getenv("NETBOX_URL")
        token = os.getenv("NETBOX_TOKEN")
        if not url or not token:
            return None, "NETBOX_URL/NETBOX_TOKEN environment variables are required for NetBox lookups."
        try:
            nb = pynetbox.api(url, token=token)
            # quick sanity call (does not load big data)
            _ = nb.status()
            return nb, None
        except Exception as e:
            return None, f"Failed to initialize NetBox client: {e}"

    @classmethod
    def _get_tenant_by_name(cls, nb, name: str):
        try:
            tenants = nb.tenancy.tenants.filter(name=name)
            if tenants:
                # Prefer exact case-insensitive match if multiple
                for t in tenants:
                    if t.name == name:
                        return t
                return tenants[0]
        except Exception:
            pass
        return None

    @classmethod
    def _get_vrf(cls, nb, vrf_name: str, tenant):
        try:
            if tenant:
                vrfs = nb.ipam.vrfs.filter(name=vrf_name, tenant_id=tenant.id)
                if vrfs:
                    # Prefer exact case match
                    for v in vrfs:
                        if v.name == vrf_name:
                            return v
                    return vrfs[0]
                # Fallback: try by name only (in case VRF is global)
                vrfs = nb.ipam.vrfs.filter(name=vrf_name)
                if vrfs:
                    for v in vrfs:
                        if v.name == vrf_name:
                            return v
                    return vrfs[0]
            else:
                vrfs = nb.ipam.vrfs.filter(name=vrf_name)
                if vrfs:
                    for v in vrfs:
                        if v.name == vrf_name:
                            return v
                    return vrfs[0]
        except Exception:
            pass
        return None

    @classmethod
    def _collect_networks(cls, data_model):
        # Try vxlan.overlay.networks first, then vxlan.overlay_services.networks
        for path in (["vxlan", "overlay", "networks"], ["vxlan", "overlay_services", "networks"]):
            nets = cls.safeget(data_model, path)
            if isinstance(nets, list):
                return nets
        return []

    @classmethod
    def safeget(cls, dct, keys):
        cur = dct
        for k in keys:
            if not isinstance(cur, dict) or k not in cur:
                return None
            cur = cur[k]
        return cur
