# VXLAN As Code - CI/CD Deployment Pipeline

This repository implements a safe, automated CI/CD pipeline for deploying Cisco Nexus Data Center VXLAN fabrics using the [Network as Code DC VXLAN Ansible Galaxy Collection](https://galaxy.ansible.com/ui/repo/published/cisco/nac_dc_vxlan/). The pipeline provides environment-based deployment workflows with automated validation, snapshot management, and delta analysis.

## 🎥 Demo Video

Watch the complete CI/CD pipeline demonstration used at Cisco Live:

![VXLAN CI/CD Demo Preview](./demo_preview.gif)

**📹 [Click here to watch the full video](./NaC_VXLAN_CICD.mp4)** _(7 minutes)_

This video showcases the end-to-end workflow including validation, staging deployment, production deployment with snapshot analysis, and delta analysis.

---

## Overview

This repository manages VXLAN fabric deployments through Infrastructure as Code (IaC) principles with a multi-stage deployment pipeline:

- **Validation Only**: Manual workflow trigger for testing configuration changes
- **Staging Deployment**: Automatic deployment when Pull Requests are opened
- **Production Deployment**: Automatic deployment when changes are merged to `main` branch, with pre/post-deployment snapshots and delta analysis

## Pipeline Architecture

The CI/CD pipeline is built using GitHub Actions with self-hosted runners and implements three distinct workflows:

### 1. Validate Configuration (Manual Trigger)
- **Trigger**: Manual workflow dispatch
- **Purpose**: Validate configuration data model without deploying
- **Environment**: Staging (for safety)
- **Use Case**: Testing changes before creating a Pull Request

### 2. Deploy to Staging (Pull Request)
- **Trigger**: Pull Request opened/updated targeting `main` branch
- **Purpose**: Deploy and validate changes in staging environment
- **Environment**: Staging Nexus Dashboard
- **Use Case**: Pre-production testing and validation

### 3. Deploy to Production (Merge to Main)
- **Trigger**: Pull Request merged to `main` branch
- **Purpose**: Deploy validated changes to production
- **Environment**: Production Nexus Dashboard
- **Features**:
  - Pre-deployment snapshot creation
  - VXLAN fabric deployment
  - Post-deployment snapshot and delta analysis
  - Automated change tracking

## Repository Structure

```
.
├── .github/workflows/
│   └── ansible-ci.yml              # Main CI/CD pipeline definition
├── host_vars/
│   └── nac-fabric1/
│       ├── fabric.nac.yml          # Fabric global configuration
│       ├── topology.nac.yml        # Switch inventory and topology
│       ├── underlay.nac.yml        # Underlay network settings
│       ├── production_overlay.nac.yml  # Production VRFs and networks
│       └── new_overlay.nac.yml     # New overlay configurations
├── group_vars/
│   └── ndfc/
│       ├── connection.yaml         # NDFC connection parameters
│       └── defaults.yaml           # Default settings
├── utilities/
│   ├── render_topology.py          # Pre-render topology templates
│   ├── serial_numbers.yaml         # Environment-specific device info
│   └── topology_template.yaml      # Topology template with placeholders
├── tests/
│   ├── nd_delta/
│   │   ├── create_snapshot.yaml    # Create ND snapshot
│   │   └── snapshot_delta.yaml     # Perform delta analysis
│   └── looking_glass/
│       └── lg.py                   # NX-OS route lookup tool
├── inventory.yaml                  # Ansible inventory
├── validate.yaml                   # Validation-only playbook
├── vxlan.yaml                      # Main deployment playbook
└── requirements.txt/yaml           # Python and Ansible dependencies
```

## Setting Up the Development Environment

For local development and testing, you'll need a Python virtual environment with Ansible and required collections.

### Prerequisites

- Python 3.10+ (we recommend 3.11)
- [pyenv](https://github.com/pyenv/pyenv) for Python version management
- Git client
- Access to Nexus Dashboard and NDFC instances

### Step 1 - Install Python Virtual Environment

Install Python 3.11 and create a virtual environment using pyenv:

```bash
# Install Python 3.11
pyenv install 3.11

# Create virtual environment
pyenv virtualenv 3.11 nac-ndfc

# Activate for this directory
cd /path/to/BRKDCN-2946
pyenv local nac-ndfc
```

### Step 2 - Install Dependencies

Install Ansible and required Python packages:

```bash
# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
pip install -r requirements.txt

# Install Ansible collections
ansible-galaxy collection install -r requirements.yaml
```

### Step 3 - Verify Installation

Verify that Ansible is correctly configured:

```bash
ansible --version
```

Expected output:

```bash
ansible [core 2.16.3]
  config file = /path/to/BRKDCN-2946/ansible.cfg
  ansible python module location = /path/to/.pyenv/versions/3.11.x/lib/python3.11/site-packages/ansible
  python version = 3.11.x
```

## CI/CD Pipeline Configuration

The GitHub Actions pipeline uses self-hosted runners and requires specific secrets and variables to be configured in your repository settings.

### Required GitHub Secrets

Navigate to **Settings → Secrets and variables → Actions → Secrets** and add:

| Secret Name | Description |
|-------------|-------------|
| `ND_USERNAME` | Nexus Dashboard username |
| `ND_PASSWORD` | Nexus Dashboard password |
| `ND_DOMAIN` | Nexus Dashboard authentication domain |
| `NDFC_SW_USERNAME` | Username for NDFC-managed switches |
| `NDFC_SW_PASSWORD` | Password for NDFC-managed switches |
| `NETBOX_TOKEN` | NetBox API token (if using NetBox validation) |

### Required GitHub Variables

Navigate to **Settings → Secrets and variables → Actions → Variables** and add:

| Variable Name | Description | Example |
|---------------|-------------|---------|
| `ND_STAGING` | Staging Nexus Dashboard IP/hostname | `10.58.31.9` |
| `ND_PRODUCTION` | Production Nexus Dashboard IP/hostname | `10.58.31.12` |
| `DC_VXLAN_RULES` | Path to custom validation rules | `custom_rules` |
| `NETBOX_URL` | NetBox URL (if using NetBox validation) | `https://netbox.local.com` |

### Self-Hosted Runner Configuration

The pipeline requires a self-hosted GitHub Actions runner with:

- Python 3.11 with pyenv
- Network connectivity to both Nexus Dashboard instances
- Proper proxy configuration (if required)
- Label: `self-hosted`

**Important**: If using a proxy, ensure the `no_proxy` environment variable includes your Nexus Dashboard IPs to avoid connection issues.

## Working with the Data Model

The VXLAN fabric configuration is defined using YAML files in the `host_vars/nac-fabric1/` directory. Each file represents a different aspect of the fabric configuration.

### Data Model Structure

```
host_vars/nac-fabric1/
├── fabric.nac.yml              # Global fabric settings (ASN, route reflectors, etc.)
├── topology.nac.yml            # Switch inventory and physical topology
├── underlay.nac.yml            # Underlay network configuration (OSPF, subnets, MTU)
├── production_overlay.nac.yml  # Production VRFs and networks
└── new_overlay.nac.yml         # New VRFs and networks for testing
```

### Topology Template System

This repository uses a templating system for topology management to support multiple environments (staging/production) with different device serial numbers and IP addresses.

**Files:**
- `utilities/topology_template.yaml` - Template with placeholders
- `utilities/serial_numbers.yaml` - Environment-specific device information
- `utilities/render_topology.py` - Script to render the template

**Usage:**

The CI/CD pipeline automatically renders the topology for each environment. For local testing:

```bash
# Render for staging
python3 utilities/render_topology.py staging

# Render for production
python3 utilities/render_topology.py production
```

### Inventory Configuration

The `inventory.yaml` file dynamically determines the Nexus Dashboard host from the environment:

```yaml
---
all:
  children:
    ndfc:
      hosts:
        nac-fabric1:
          ansible_host: "{{ lookup('env', 'ND_HOST') }}"
```

The `ND_HOST` environment variable is automatically set by the CI/CD pipeline based on the target environment (staging or production).

## CI/CD Workflow Details

### Workflow File

The main workflow is defined in `.github/workflows/ansible-ci.yml` and contains four jobs:

#### 1. Validate Job
- **Trigger**: `workflow_dispatch` (manual)
- **Purpose**: Validate configuration without deployment
- **Steps**:
  1. Checkout code
  2. Set up Python 3.11
  3. Install dependencies
  4. Render topology for staging
  5. Run validation playbook
  6. Generate summary

#### 2. Deploy to Staging Job
- **Trigger**: Pull request to `main` branch
- **Purpose**: Test changes in staging environment
- **Steps**:
  1. Checkout code
  2. Set up Python 3.11
  3. Install dependencies
  4. Render topology for staging
  5. Deploy to staging environment
  6. Generate deployment summary

#### 3. Deploy to Production Job
- **Trigger**: Push to `main` branch (PR merge)
- **Purpose**: Deploy to production with change tracking
- **Steps**:
  1. Checkout code
  2. Set up Python 3.11
  3. Install dependencies
  4. Render topology for production
  5. **Create pre-deployment snapshot**
  6. Deploy to production environment
  7. **Perform delta analysis**
  8. Generate deployment summary with snapshot details

### Snapshot and Delta Analysis

Production deployments include automated snapshot creation and delta analysis using Cisco Nexus Dashboard:

1. **Pre-Deployment Snapshot**: Creates a baseline snapshot before changes
2. **Deployment**: Applies configuration changes to the fabric
3. **Post-Deployment Snapshot**: Automatically captured after deployment
4. **Delta Analysis**: Compares pre and post snapshots to identify changes

The delta analysis results are saved as JSON files (git-ignored) and can be reviewed for:
- Configuration changes
- Topology changes
- Anomalies or issues introduced by the deployment

## Understanding the Ansible Roles

The collection uses multiple roles executed in sequence:

### Validate Role: `cisco.nac_dc_vxlan.validate`

Validates the data model for correctness and consistency. Features:
- Schema validation
- Custom validation rules (Python-based)
- NetBox integration for source-of-truth validation
- Pre-deployment safety checks

### Create Role: `cisco.nac_dc_vxlan.dtc.create`

Prepares the fabric configuration by:
- Processing the data model
- Generating NDFC templates
- Preparing fabric state for deployment

### Deploy Role: `cisco.nac_dc_vxlan.dtc.deploy`

Deploys the fabric configuration to:
- NDFC controller
- Managed network devices
- Applies pending changes

### Remove Role: `cisco.nac_dc_vxlan.dtc.remove`

Removes configurations not defined in the data model. **Safety feature**: Requires explicit enablement in `group_vars/ndfc/defaults.yaml`:

```yaml
# Control Parameters for 'Remove' role tasks
network_delete_mode: false
vrf_delete_mode: false
policy_delete_mode: false
# ... etc
```

Set to `true` only when you want to allow removal of configurations.

## Main Playbooks

### validate.yaml

Runs only the validation role without making changes:

```yaml
---
- hosts: nac-fabric1
  any_errors_fatal: true
  gather_facts: no
  roles:
    - role: cisco.nac_dc_vxlan.validate
```

**Usage:**
```bash
ansible-playbook -i inventory.yaml validate.yaml
```

### vxlan.yaml

Full deployment playbook with all roles:

```yaml
---
- hosts: nac-fabric1
  any_errors_fatal: true
  gather_facts: no
  roles:
    - role: cisco.nac_dc_vxlan.validate
    - role: cisco.nac_dc_vxlan.dtc.create
      tags: 'role_create'
    - role: cisco.nac_dc_vxlan.dtc.deploy
      tags: 'role_deploy'
    - role: cisco.nac_dc_vxlan.dtc.remove
      tags: 'role_remove'
```

**Role-level tags** allow selective execution:

```bash
# Run only validation and create
ansible-playbook -i inventory.yaml vxlan.yaml --tags role_create

# Run only deploy
ansible-playbook -i inventory.yaml vxlan.yaml --tags role_deploy

# Skip remove role
ansible-playbook -i inventory.yaml vxlan.yaml --skip-tags role_remove
```

## Local Development and Testing

For local testing without the CI/CD pipeline:

### Set Environment Variables

```bash
# Nexus Dashboard credentials
export ND_USERNAME=admin
export ND_PASSWORD=YourPassword123
export ND_DOMAIN=local

# Switch credentials
export NDFC_SW_USERNAME=admin
export NDFC_SW_PASSWORD=YourPassword123

# Target environment
export ND_HOST=10.58.31.9  # Staging
# or
export ND_HOST=10.58.31.12  # Production

# Optional: Custom validation rules
export DC_VXLAN_RULES=custom_rules/netbox_validation.py

# Optional: NetBox integration
export NETBOX_URL=https://netbox.local
export NETBOX_TOKEN=your_netbox_token
```

### Run Locally

```bash
# Render topology for your environment
python3 utilities/render_topology.py staging

# Validate only
ansible-playbook -i inventory.yaml validate.yaml

# Full deployment
ansible-playbook -i inventory.yaml vxlan.yaml

# Deploy without remove operations
ansible-playbook -i inventory.yaml vxlan.yaml --skip-tags role_remove
```

## Git Workflow Best Practices

### Development Flow

1. **Create Feature Branch**:
   ```bash
   git checkout -b feature/add-new-vrf
   ```

2. **Make Changes**: Edit data model files in `host_vars/nac-fabric1/`

3. **Test Locally** (Optional):
   ```bash
   export ND_HOST=10.58.31.9  # Staging
   python3 utilities/render_topology.py staging
   ansible-playbook -i inventory.yaml validate.yaml
   ```

4. **Commit and Push**:
   ```bash
   git add host_vars/
   git commit -m "Add new VRF for Application X"
   git push origin feature/add-new-vrf
   ```

5. **Create Pull Request**: Opens PR to `main` branch
   - ✅ Automatically triggers staging deployment
   - Review changes in staging environment
   - Verify deployment succeeded

6. **Merge to Main**: After PR approval
   - ✅ Automatically triggers production deployment
   - Creates pre-deployment snapshot
   - Deploys changes
   - Performs delta analysis
   - Review delta analysis results

### Manual Validation

If you want to validate configuration without creating a PR:

1. Go to **Actions** tab in GitHub
2. Select **VXLAN As Code - Safe Deployment** workflow
3. Click **Run workflow**
4. Select your branch
5. Click **Run workflow**

This triggers validation-only mode without deployment.

## Troubleshooting

### Common Issues

#### 1. Topology Not Rendering

**Symptom**: Template placeholders remain in `topology.yaml`

**Solution**: Run the render script manually:
```bash
python3 utilities/render_topology.py staging
```

#### 2. Connection Timeout to Nexus Dashboard

**Symptom**: `Connection timeout` or `Unable to connect` errors

**Solution**: Check proxy configuration. If using a proxy, ensure `no_proxy` includes ND IPs:
```bash
export no_proxy="localhost,127.0.0.1,10.58.31.9,10.58.31.12"
```

For self-hosted runners, restart the runner service after updating environment variables.

#### 3. Authentication Failures

**Symptom**: `401 Unauthorized` or `Authentication failed`

**Solution**: Verify GitHub secrets are correctly set:
- Check `ND_USERNAME` and `ND_PASSWORD` in repository secrets
- Ensure credentials are correct for both staging and production
- Verify `ND_DOMAIN` if using external authentication

#### 4. Workflow Not Triggering

**Symptom**: PR or merge doesn't trigger workflow

**Solution**: 
- Verify workflow file is on the target branch
- Check workflow triggers in `.github/workflows/ansible-ci.yml`
- Ensure self-hosted runner is online and labeled correctly

#### 5. Delta Analysis Fails

**Symptom**: Delta analysis step fails or times out

**Solution**:
- Check pre-deployment snapshot was created successfully
- Verify `assurance_job_id.txt` file exists and contains valid job ID
- Increase timeout values in `snapshot_delta.yaml` if needed

### Viewing Logs

**GitHub Actions**:
- Navigate to **Actions** tab
- Select the workflow run
- Click on job name to view detailed logs

**Ansible Verbose Mode** (local):
```bash
ansible-playbook -i inventory.yaml vxlan.yaml -vvv
```

## Security Best Practices

1. **Never commit credentials** to the repository
2. **Use GitHub Secrets** for all sensitive data
3. **Rotate passwords** periodically
4. **Use least-privilege accounts** for automation
5. **Enable branch protection** on `main` branch
6. **Require PR reviews** before merging to `main`
7. **Use signed commits** for audit trail

## Additional Resources

- [Network as Code DC VXLAN Collection](https://galaxy.ansible.com/ui/repo/published/cisco/nac_dc_vxlan/)
- [Cisco Nexus Dashboard Documentation](https://www.cisco.com/c/en/us/support/cloud-systems-management/nexus-dashboard/series.html)
- [Ansible Documentation](https://docs.ansible.com/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)

## Support and Contribution

For issues, questions, or contributions, please:
1. Check existing issues in the repository
2. Create a new issue with detailed description
3. Include relevant logs and error messages
4. Follow the contribution guidelines

---

## ⚠️ Disclaimer

**IMPORTANT**: This pipeline was built for a Cisco Live demonstration and educational purposes only. 

**USE AT YOUR OWN RISK**: This code is provided "as-is" without warranty of any kind, either expressed or implied. The author and Cisco Systems, Inc. make no representations or warranties regarding the accuracy, reliability, or suitability of this code for production use.

**NOT FOR PRODUCTION**: This is a demonstration environment and is **NOT supported** by Cisco TAC or the author for production deployments. If you choose to use this code in a production environment:
- You do so entirely at your own risk
- You are solely responsible for any network outages, data loss, or other issues that may occur
- Thoroughly test and validate in your own lab environment first
- Adapt the code to meet your specific requirements and security policies
- Ensure you have proper change control and rollback procedures in place

**NO LIABILITY**: Neither the author nor Cisco Systems, Inc. shall be held liable for any damages, including but not limited to network downtime, data loss, or any other direct, indirect, incidental, or consequential damages arising from the use of this code.

Always test changes in staging before deploying to production. When in doubt, consult with Cisco Professional Services or your Cisco account team for production-ready solutions.
