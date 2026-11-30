#!/usr/bin/env python3
"""
Check repository health: CI status, Dependabot alerts, security advisories, branch protection.
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any


def run_gh_command(args: List[str]) -> Dict[str, Any]:
    """Run gh command and return parsed JSON."""
    cmd = ['gh'] + args + ['--json']
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(f"gh command failed: {result.stderr}")
    return json.loads(result.stdout)


def get_workflow_runs(owner_repo: str) -> List[Dict[str, Any]]:
    """Get recent workflow runs for a repository."""
    result = run_gh_command([
        'api', f'/repos/{owner_repo}/actions/runs',
        '--paginate', '--json', 'name,status,conclusion,createdAt,headBranch,headSha,htmlUrl'
    ])
    return result[:20]  # Limit to 20 most recent


def get_dependabot_alerts(owner_repo: str) -> List[Dict[str, Any]]:
    """Get Dependabot alerts for a repository."""
    try:
        result = run_gh_command([
            'api', f'/repos/{owner_repo}/dependabot/alerts',
            '--paginate', '--json', 'number,state,dependency,securityAdvisory,createdAt,dismissedAt'
        ])
        return result
    except RuntimeError as e:
        if '404' in str(e) or '403' in str(e):
            return []  # Dependabot not enabled or no access
        raise


def get_security_advisories(owner_repo: str) -> List[Dict[str, Any]]:
    """Get security advisories for a repository."""
    try:
        # GitHub doesn't have a direct repo-level security advisories API
        # This is a placeholder - would need GraphQL or different approach
        return []
    except Exception:
        return []


def get_branch_protection(owner_repo: str, branch: str = 'main') -> Dict[str, Any]:
    """Get branch protection rules for a repository."""
    try:
        result = run_gh_command([
            'api', f'/repos/{owner_repo}/branches/{branch}/protection',
            '--json', 'requiredStatusChecks,enforceAdmins,requiredPullRequestReviews,restrictions'
        ])
        return {
            'enabled': True,
            'branch': branch,
            'required_status_checks': result.get('required_status_checks', {}),
            'enforce_admins': result.get('enforce_admins', {}),
            'required_pr_reviews': result.get('required_pull_request_reviews', {}),
            'restrictions': result.get('restrictions', {})
        }
    except RuntimeError as e:
        if '404' in str(e):
            return {'enabled': False, 'branch': branch, 'error': 'No branch protection'}
        raise


def check_repository_health(owner_repo: str, default_branch: str = 'main') -> Dict[str, Any]:
    """Check complete health for a single repository."""
    print(f"Checking health for {owner_repo}...")
    
    # CI Status - get recent workflow runs
    workflow_runs = get_workflow_runs(owner_repo)
    
    # Group by workflow name, get latest status
    workflows_by_name = {}
    for run in workflow_runs:
        name = run.get('name', 'Unknown')
        if name not in workflows_by_name:
            workflows_by_name[name] = run
    
    workflows = []
    for name, run in workflows_by_name.items():
        workflows.append({
            'name': name,
            'status': run.get('status'),
            'conclusion': run.get('conclusion'),
            'last_run': run.get('createdAt'),
            'branch': run.get('headBranch'),
            'sha': run.get('headSha', '')[:7],
            'url': run.get('htmlUrl')
        })
    
    # Overall CI status
    ci_status = 'unknown'
    if workflows:
        latest = workflows[0]
        ci_status = latest.get('conclusion', latest.get('status', 'unknown'))
    
    # Dependabot alerts
    dependabot_alerts = get_dependabot_alerts(owner_repo)
    open_alerts = [a for a in dependabot_alerts if a.get('state') == 'open']
    closed_alerts = [a for a in dependabot_alerts if a.get('state') == 'dismissed']
    
    dependabot_summary = []
    for alert in open_alerts[:5]:
        dep = alert.get('dependency', {})
        adv = alert.get('securityAdvisory', {})
        dependabot_summary.append({
            'package': dep.get('package', {}).get('name', 'unknown'),
            'ecosystem': dep.get('package', {}).get('ecosystem', 'unknown'),
            'severity': adv.get('severity', 'unknown'),
            'status': alert.get('state'),
            'cve': adv.get('ghsaId', adv.get('cveId', 'N/A')),
            'url': adv.get('url', '')
        })
    
    # Security advisories (placeholder)
    security_advisories = get_security_advisories(owner_repo)
    
    # Branch protection
    branch_protection = get_branch_protection(owner_repo, default_branch)
    
    return {
        'full_name': owner_repo,
        'ci_status': {
            'status': ci_status,
            'last_run': workflows[0].get('last_run') if workflows else None,
            'workflows': workflows
        },
        'dependabot': {
            'open': len(open_alerts),
            'closed': len(closed_alerts),
            'total': len(dependabot_alerts),
            'alerts': dependabot_summary
        },
        'security': {
            'count': len(security_advisories),
            'advisories': security_advisories
        },
        'branch_protection': branch_protection
    }


def main():
    parser = argparse.ArgumentParser(description='Check GitHub repository health')
    parser.add_argument('--repos', help='Comma-separated list of owner/repo')
    parser.add_argument('--output', required=True, help='Output JSON file path')
    parser.add_argument('--config', default='config/repos.json', help='Config file path')
    
    args = parser.parse_args()
    
    # Determine repositories to process
    if args.repos:
        repos = [r.strip() for r in args.repos.split(',') if r.strip()]
    else:
        # Load from config
        with open(args.config) as f:
            config = json.load(f)
        repos = []
        for r in config.get('repositories', []):
            if r.get('type') == 'github':
                repos.append((r['full_name'], r.get('default_branch', 'main')))
    
    if not repos:
        print("No repositories to process")
        sys.exit(1)
    
    print(f"Processing {len(repos)} repositories")
    
    # Check health for each repo
    health_data = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'repositories': []
    }
    
    for item in repos:
        if isinstance(item, tuple):
            repo, branch = item
        else:
            repo, branch = item, 'main'
        
        try:
            repo_health = check_repository_health(repo, branch)
            health_data['repositories'].append(repo_health)
            print(f"  ✓ {repo}")
        except Exception as e:
            print(f"  ✗ {repo}: {e}")
            health_data['repositories'].append({
                'full_name': repo,
                'error': str(e)
            })
    
    # Ensure output directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    
    # Write output
    with open(args.output, 'w') as f:
        json.dump(health_data, f, indent=2)
    
    print(f"\nHealth check saved to {args.output}")
    print(f"Total repositories: {len(health_data['repositories'])}")


if __name__ == '__main__':
    main()