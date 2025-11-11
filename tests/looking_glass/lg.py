#!/usr/bin/env python3
"""
NX-OS Route Lookup Tool using Netmiko
Checks for exact route matches and longer prefixes in the routing table.
"""

import re
import os
import argparse
from netmiko import ConnectHandler
from typing import List, Dict, Tuple


def search_routes(
    device: dict,
    routes: str,
    exclude_routes: List[str] = None
) -> Dict[str, Dict[str, any]]:
    """
    Search for routes in NX-OS routing table.
    
    Args:
        device: Netmiko device connection parameters
        routes: Semicolon-separated list of routes to check
        exclude_routes: List of routes to ignore (e.g., ['0.0.0.0/0', '::/0'])
    
    Returns:
        Dictionary with route check results
    """
    if exclude_routes is None:
        exclude_routes = ['0.0.0.0/0', '0.0.0.0']  # Default routes to ignore
    
    results = {}
    
    # Connect to the device
    print(f"Connecting to {device.get('host', 'device')}...")
    with ConnectHandler(**device) as net_connect:
        # Split routes by semicolon
        route_list = [r.strip() for r in routes.split(";") if r.strip()]
        
        for route in route_list:
            print(f"\n{'='*60}")
            print(f"Checking route: {route}")
            print(f"{'='*60}")
            
            route_info = {
                'route': route,
                'exact_match': False,
                'exact_match_details': None,
                'longer_prefix_found': False,
                'longer_prefixes': [],
                'next_hop': None,
                'via_excluded_route': False
            }
            
            # Check for exact route match
            exact_output = net_connect.send_command(f"show ip route {route}")
            
            # Parse exact match
            exact_match, next_hop = parse_route_output(exact_output, route)
            route_info['exact_match'] = exact_match
            route_info['exact_match_details'] = exact_output if exact_match else None
            route_info['next_hop'] = next_hop
            
            # Check if route is pointing to an excluded route (like default)
            if next_hop and any(excl in exact_output for excl in exclude_routes):
                route_info['via_excluded_route'] = True
                print(f"⚠️  Route {route} points to excluded route (likely default)")
            
            if exact_match and not route_info['via_excluded_route']:
                print(f"✅ Exact match found for {route}")
                print(f"   Next hop: {next_hop}")
            elif exact_match and route_info['via_excluded_route']:
                print(f"⚠️  Route found but via excluded route")
            else:
                print(f"❌ No exact match for {route}")
            
            # Check for longer prefixes
            longer_output = net_connect.send_command(
                f"show ip route longer-prefixes {route}"
            )
            
            # Parse longer prefixes
            longer_prefixes = parse_longer_prefixes(longer_output, route, exclude_routes)
            route_info['longer_prefix_found'] = len(longer_prefixes) > 0
            route_info['longer_prefixes'] = longer_prefixes
            
            if longer_prefixes:
                print(f"📋 Longer prefixes found ({len(longer_prefixes)}):")
                for prefix in longer_prefixes[:5]:  # Show first 5
                    print(f"   - {prefix}")
                if len(longer_prefixes) > 5:
                    print(f"   ... and {len(longer_prefixes) - 5} more")
            else:
                print(f"❌ No longer prefixes found")
            
            results[route] = route_info
    
    return results


def parse_route_output(output: str, route: str) -> Tuple[bool, str]:
    """
    Parse 'show ip route' output to determine if route exists.
    
    Args:
        output: Command output
        route: Route being searched
    
    Returns:
        Tuple of (route_exists, next_hop)
    """
    # Check for common indicators of route presence
    if "% Network not in table" in output:
        return False, None
    
    if "Routing entry for" in output or "Route not found" not in output:
        # Extract next hop
        # Pattern for NX-OS: "*via 10.1.1.1" or "via 10.1.1.1, Eth1/1"
        next_hop_match = re.search(r'\*?\s*via\s+([\d\.]+)', output)
        if next_hop_match:
            return True, next_hop_match.group(1)
        return True, "unknown"
    
    return False, None


def parse_longer_prefixes(
    output: str,
    base_route: str,
    exclude_routes: List[str]
) -> List[str]:
    """
    Parse 'show ip route longer-prefixes' output.
    
    Args:
        output: Command output
        base_route: Base route being searched
        exclude_routes: Routes to exclude from results
    
    Returns:
        List of longer prefix routes found
    """
    prefixes = []
    
    # Pattern to match route entries in NX-OS
    # Examples: "10.1.1.0/24" or "192.168.1.0/25"
    route_pattern = re.compile(r'(\d+\.\d+\.\d+\.\d+/\d+)')
    
    for line in output.split('\n'):
        match = route_pattern.search(line)
        if match:
            prefix = match.group(1)
            # Exclude routes in the exclusion list
            if prefix not in exclude_routes and prefix != base_route:
                if prefix not in prefixes:
                    prefixes.append(prefix)
    
    return prefixes


def print_summary(results: Dict[str, Dict]) -> None:
    """Print summary of route check results."""
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    
    total = len(results)
    exact_matches = sum(1 for r in results.values() if r['exact_match'] and not r['via_excluded_route'])
    via_excluded = sum(1 for r in results.values() if r['via_excluded_route'])
    with_longer = sum(1 for r in results.values() if r['longer_prefix_found'])
    not_found = sum(1 for r in results.values() if not r['exact_match'] and not r['longer_prefix_found'])
    
    print(f"Total routes checked: {total}")
    print(f"✅ Exact matches: {exact_matches}")
    print(f"⚠️  Via excluded route: {via_excluded}")
    print(f"📋 With longer prefixes: {with_longer}")
    print(f"❌ Not found: {not_found}")
    
    print("\n" + "-"*80)
    print("Routes NOT found (no exact match or longer prefix):")
    print("-"*80)
    for route, info in results.items():
        if not info['exact_match'] and not info['longer_prefix_found']:
            print(f"  - {route}")


if __name__ == "__main__":
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description='Check routes in NX-OS routing table',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --host 10.1.1.1 --routes "10.1.1.0/24;192.168.1.0/24"
  %(prog)s -H 10.1.1.1 -r "172.16.0.0/16" -u admin -p password
  %(prog)s -H 10.1.1.1 -r "10.0.0.0/8" --exclude "0.0.0.0/0;10.0.0.0/8"
        """
    )
    
    parser.add_argument(
        '-H', '--host',
        required=True,
        help='NX-OS device hostname or IP address'
    )
    parser.add_argument(
        '-r', '--routes',
        required=True,
        help='Semicolon-separated list of routes to check (e.g., "10.1.1.0/24;192.168.1.0/24")'
    )
    parser.add_argument(
        '-u', '--username',
        default=os.getenv('DEVICE_USERNAME', 'admin'),
        help='Username for device authentication (default: $DEVICE_USERNAME or "admin")'
    )
    parser.add_argument(
        '-p', '--password',
        default=os.getenv('DEVICE_PASSWORD'),
        help='Password for device authentication (default: $DEVICE_PASSWORD)'
    )
    
    args = parser.parse_args()
    
    # Check if password is provided
    if not args.password:
        parser.error("Password is required. Provide via -p/--password or set DEVICE_PASSWORD environment variable.")
    
    # Build device parameters
    device_params = {
        'device_type': 'cisco_nxos',
        'host': args.host,
        'username': args.username,
        'password': args.password,
    }
    
    # Parse excluded routes
    excluded_routes = ["0.0.0.0/0","10.0.0.0/8"]
    
    # Run the check
    results = search_routes(device_params, args.routes, excluded_routes)
    
    # Print summary
    print_summary(results)