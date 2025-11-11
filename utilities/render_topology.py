#!/usr/bin/env python3
"""
Pre-render topology.yaml with environment-specific values
This script reads serial_numbers.yaml and topology_template.yaml,
then generates topology.yaml with actual values for the specified environment.
"""

import sys
import yaml
from pathlib import Path

def render_topology(environment='staging'):
    """Render topology with environment-specific device info"""
    
    base_dir = Path(__file__).parent
    
    # Load device info
    with open(base_dir / 'serial_numbers.yaml') as f:
        data = yaml.safe_load(f)
        device_info = data['device_info'][environment]
    
    # Load topology template
    with open(base_dir / 'topology_template.yaml') as f:
        topology_content = f.read()
    
    # Replace all device references
    for device_name, device_data in device_info.items():
        # Replace serial number
        topology_content = topology_content.replace(
            f"{{{{ device_info__{device_name}__serial }}}}",
            device_data['serial']
        )
        # Replace IP address
        topology_content = topology_content.replace(
            f"{{{{ device_info__{device_name}__ip_address }}}}",
            device_data['ip_address']
        )
    
    # Write rendered topology
    with open(base_dir / '../host_vars/nac-fabric1/topology.yaml', 'w') as f:
        f.write(topology_content)
    
    print(f"✅ Rendered topology.yaml for {environment} environment")

if __name__ == '__main__':
    env = sys.argv[1] if len(sys.argv) > 1 else 'staging'
    render_topology(env)
