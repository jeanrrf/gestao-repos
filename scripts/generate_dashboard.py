#!/usr/bin/env python3
"""
Generate HTML dashboard and Markdown report from inventory, health, Vercel, and audit data.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


def load_json(path: str) -> Optional[Dict[str, Any]]:
    """Load JSON file, return None if not found or invalid."""
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def format_date(date_str: str) -> str:
    """Format ISO date string for display."""
    try:
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        return dt.strftime('%Y-%m-%d %H:%M UTC')
    except Exception:
        return date_str


def get_ci_status_badge(status: str) -> str:
    """Get HTML badge for CI status."""
    status_lower = status.lower() if status else 'unknown'
    colors = {
        'success': '#28a745',
        'failure': '#dc3545',
        'cancelled': '#6a737d',
        'skipped': '#6a737d',
        'in_progress': '#0366d6',
        'queued': '#6a737d',
        'unknown': '#6a737d'
    }
    color = colors.get(status_lower, '#6a737d')
    return f'<span class="badge" style="background-color: {color}">{status.upper()}</span>'


def get_audit_status_badge(status: str) -> str:
    """Get HTML badge for audit status."""
    status_colors = {
        'clean_synced': '#28a745',
        'missing': '#dc3545',
        'not_git_repo': '#ffa500',
        'behind_remote': '#0366d6',
        'ahead_local': '#6f42c1',
        'diverged': '#dc3545',
        'uncommitted_changes': '#ffa500',
        'sha_mismatch': '#6a737d',
        'error': '#dc3545',
        'unknown': '#6a737d'
    }
    color = status_colors.get(status, '#6a737d')
    label = status.replace('_', ' ').title()
    return f'<span class="badge" style="background-color: {color}">{label}</span>'


def generate_repo_card(repo: Dict[str, Any], health: Dict[str, Any] = None, 
                       vercel: Dict[str, Any] = None, audit: Dict[str, Any] = None) -> str:
    """Generate HTML card for a repository."""
    full_name = repo.get('full_name', 'Unknown')
    name = repo.get('name', full_name)
    url = repo.get('url', f'https://github.com/{full_name}')
    default_branch = repo.get('default_branch', 'main')
    
    # Last commit
    last_commit = repo.get('last_commit', {})
    commit_sha = last_commit.get('sha', 'N/A')[:7]
    commit_author = last_commit.get('author', 'Unknown')
    commit_date = format_date(last_commit.get('date', ''))
    commit_msg = last_commit.get('message', 'No message')
    
    # Counts
    open_issues = repo.get('open_issues_count', 0)
    open_prs = repo.get('open_prs_count', 0)
    branches = repo.get('branches_count', 0)
    
    # Health data
    ci_status = 'unknown'
    dependabot_open = 0
    branch_protected = False
    
    if health:
        ci_status = health.get('ci_status', {}).get('status', 'unknown')
        dependabot_open = health.get('dependabot', {}).get('open', 0)
        branch_protected = health.get('branch_protection', {}).get('enabled', False)
    
    # Vercel data
    vercel_deployments = []
    if vercel and vercel.get('deployments'):
        for d in vercel['deployments']:
            if d.get('project') == name:
                vercel_deployments.append(d)
    
    # Audit data
    audit_status = 'unknown'
    audit_action = 'none'
    audit_details = []
    local_sha = None
    remote_sha = None
    
    if audit:
        audit_status = audit.get('status', 'unknown')
        audit_action = audit.get('recommended_action', 'none')
        audit_details = audit.get('action_details', [])
        local_status = audit.get('local_status', {})
        local_sha = local_status.get('local_head_sha')
        remote_sha = audit.get('remote_head_sha')
    
    card = f'''
    <div class="repo-card">
        <div class="repo-header">
            <h3><a href="{url}" target="_blank">{name}</a></h3>
            <span class="repo-full-name">{full_name}</span>
        </div>
        
        <div class="repo-meta">
            <div class="meta-item">
                <span class="meta-label">Branch:</span>
                <span class="meta-value">{default_branch}</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Branches:</span>
                <span class="meta-value">{branches}</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Open Issues:</span>
                <span class="meta-value count-issues">{open_issues}</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Open PRs:</span>
                <span class="meta-value count-prs">{open_prs}</span>
            </div>
        </div>
        
        <div class="repo-commit">
            <div class="commit-label">Last Commit</div>
            <div class="commit-info">
                <code class="commit-sha">{commit_sha}</code>
                <span class="commit-author">by {commit_author}</span>
                <span class="commit-date">{commit_date}</span>
            </div>
            <div class="commit-message">{commit_msg}</div>
        </div>
        
        <div class="repo-health">
            <div class="health-item">
                <span class="health-label">CI:</span>
                {get_ci_status_badge(ci_status)}
            </div>
            <div class="health-item">
                <span class="health-label">Dependabot:</span>
                <span class="badge {'badge-warning' if dependabot_open > 0 else 'badge-success'}">{dependabot_open} open</span>
            </div>
            <div class="health-item">
                <span class="health-label">Branch Protection:</span>
                <span class="badge {'badge-success' if branch_protected else 'badge-danger'}">
                    {'Enabled' if branch_protected else 'Disabled'}
                </span>
            </div>
            <div class="health-item">
                <span class="health-label">Local Sync:</span>
                {get_audit_status_badge(audit_status)}
            </div>
        </div>
        
        {generate_audit_section(audit) if audit else ''}
        
        {generate_vercel_section(vercel_deployments) if vercel_deployments else ''}
    </div>
    '''
    return card


def generate_audit_section(audit: Dict[str, Any]) -> str:
    """Generate local audit section."""
    if not audit:
        return ''
    
    local_status = audit.get('local_status', {})
    local_sha = local_status.get('local_head_sha', 'N/A')[:7] if local_status.get('local_head_sha') else 'N/A'
    remote_sha = audit.get('remote_head_sha', 'N/A')[:7] if audit.get('remote_head_sha') else 'N/A'
    action = audit.get('recommended_action', 'none')
    details = audit.get('action_details', [])
    
    html = '<div class="repo-audit"><div class="audit-label">Local Audit</div>'
    
    html += f'''
    <div class="audit-info">
        <div class="audit-sha">
            <span class="audit-label">Local:</span>
            <code>{local_sha}</code>
        </div>
        <div class="audit-sha">
            <span class="audit-label">Remote:</span>
            <code>{remote_sha}</code>
        </div>
    </div>
    '''
    
    if action != 'none':
        html += f'<div class="audit-action"><strong>Action:</strong> {action.replace("_", " ").title()}</div>'
    
    if details:
        html += '<div class="audit-details"><strong>Details:</strong><ul>'
        for detail in details:
            html += f'<li>{detail}</li>'
        html += '</ul></div>'
    
    html += '</div>'
    return html


def generate_vercel_section(deployments: List[Dict[str, Any]]) -> str:
    """Generate Vercel deployments section."""
    if not deployments:
        return ''
    
    html = '<div class="repo-vercel"><div class="vercel-label">Vercel Deployments</div>'
    for d in deployments[:3]:
        state = d.get('readyState', d.get('state', 'UNKNOWN'))
        url = d.get('url', '')
        created = format_date(d.get('createdAt', ''))
        commit = d.get('meta', {}).get('githubCommitSha', '')[:7]
        
        state_class = {
            'READY': 'badge-success',
            'BUILDING': 'badge-info',
            'ERROR': 'badge-danger',
            'CANCELED': 'badge-warning'
        }.get(state, 'badge-unknown')
        
        html += f'''
        <div class="vercel-deployment">
            <span class="badge {state_class}">{state}</span>
            <span class="vercel-commit">{commit}</span>
            <span class="vercel-date">{created}</span>
            <a href="https://{url}" target="_blank" class="vercel-url">{url}</a>
        </div>
        '''
    html += '</div>'
    return html


def generate_html_dashboard(inventory: Dict[str, Any], health: Dict[str, Any], 
                           vercel: Dict[str, Any], audit: Dict[str, Any]) -> str:
    """Generate complete HTML dashboard."""
    
    # Create lookup maps
    health_map = {r['full_name']: r for r in health.get('repositories', [])} if health else {}
    vercel_map = {}
    if vercel and vercel.get('deployments'):
        for d in vercel['deployments']:
            proj = d.get('project', '')
            vercel_map.setdefault(proj, []).append(d)
    audit_map = {}
    if audit and audit.get('repositories'):
        for r in audit['repositories']:
            audit_map[r['full_name']] = r
    
    # Generate repo cards
    repo_cards = []
    for repo in inventory.get('repositories', []):
        if repo.get('error'):
            continue
        full_name = repo.get('full_name', '')
        repo_health = health_map.get(full_name)
        repo_vercel = {'deployments': vercel_map.get(repo.get('name', ''), [])}
        repo_audit = audit_map.get(full_name)
        repo_cards.append(generate_repo_card(repo, repo_health, repo_vercel, repo_audit))
    
    # Summary stats
    valid_repos = [r for r in inventory.get('repositories', []) if not r.get('error')]
    total_repos = len(valid_repos)
    total_issues = sum(r.get('open_issues_count', 0) for r in valid_repos)
    total_prs = sum(r.get('open_prs_count', 0) for r in valid_repos)
    healthy_ci = sum(1 for r in health_map.values() if r.get('ci_status', {}).get('status') == 'success')
    dependabot_total = sum(r.get('dependabot', {}).get('open', 0) for r in health_map.values())
    
    # Audit summary
    audit_summary = {'clean_synced': 0, 'issues': 0}
    if audit and audit.get('summary'):
        audit_summary = audit['summary']
    
    timestamp = inventory.get('timestamp', datetime.utcnow().isoformat() + 'Z')
    
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Repository Management Dashboard</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>📊 Repository Management Dashboard</h1>
            <p class="subtitle">Centralized monitoring for jeanrrf repositories</p>
            <p class="last-updated">Last updated: {format_date(timestamp)}</p>
        </header>
        
        <div class="summary-cards">
            <div class="summary-card">
                <div class="summary-value">{total_repos}</div>
                <div class="summary-label">Repositories</div>
            </div>
            <div class="summary-card">
                <div class="summary-value">{total_issues}</div>
                <div class="summary-label">Open Issues</div>
            </div>
            <div class="summary-card">
                <div class="summary-value">{total_prs}</div>
                <div class="summary-label">Open PRs</div>
            </div>
            <div class="summary-card">
                <div class="summary-value">{healthy_ci}/{len(health_map)}</div>
                <div class="summary-label">Healthy CI</div>
            </div>
            <div class="summary-card">
                <div class="summary-value">{dependabot_total}</div>
                <div class="summary-label">Dependabot Alerts</div>
            </div>
            <div class="summary-card">
                <div class="summary-value">{audit_summary.get('clean_synced', 0)}/{total_repos}</div>
                <div class="summary-label">Synced Locally</div>
            </div>
        </div>
        
        <div class="repo-grid">
            {''.join(repo_cards)}
        </div>
        
        <footer>
            <p>Generated by <a href="https://github.com/jeanrrf/gestao-repos" target="_blank">gestao-repos</a> • 
            <a href="https://github.com/jeanrrf/gestao-repos/actions" target="_blank">View Workflows</a></p>
        </footer>
    </div>
</body>
</html>
'''
    return html


def generate_markdown_report(inventory: Dict[str, Any], health: Dict[str, Any], 
                            vercel: Dict[str, Any], audit: Dict[str, Any]) -> str:
    """Generate Markdown report."""
    health_map = {r['full_name']: r for r in health.get('repositories', [])} if health else {}
    audit_map = {}
    if audit and audit.get('repositories'):
        for r in audit['repositories']:
            audit_map[r['full_name']] = r
    
    timestamp = inventory.get('timestamp', datetime.utcnow().isoformat() + 'Z')
    
    valid_repos = [r for r in inventory.get('repositories', []) if not r.get('error')]
    
    md = f'''# Weekly Repository Report
**Generated:** {format_date(timestamp)}  
**Repositories:** {len(valid_repos)}

---

## Summary

| Metric | Value |
|--------|-------|
| Total Repositories | {len(valid_repos)} |
| Open Issues | {sum(r.get('open_issues_count', 0) for r in valid_repos)} |
| Open PRs | {sum(r.get('open_prs_count', 0) for r in valid_repos)} |
| Healthy CI | {sum(1 for r in health_map.values() if r.get('ci_status', {}).get('status') == 'success')} / {len(health_map)} |
| Dependabot Alerts (Open) | {sum(r.get('dependabot', {}).get('open', 0) for r in health_map.values())} |
| Local Sync Status | {audit.get('summary', {}).get('clean_synced', 0)}/{len(valid_repos)} synced |

---

## Repository Details

'''
    
    for repo in inventory.get('repositories', []):
        if repo.get('error'):
            md += f"### ❌ {repo.get('full_name', 'Unknown')}\n\nError: {repo['error']}\n\n---\n\n"
            continue
        
        full_name = repo.get('full_name', 'Unknown')
        name = repo.get('name', full_name)
        url = repo.get('url', f'https://github.com/{full_name}')
        default_branch = repo.get('default_branch', 'main')
        
        last_commit = repo.get('last_commit', {})
        commit_sha = last_commit.get('sha', 'N/A')[:7]
        commit_author = last_commit.get('author', 'Unknown')
        commit_date = format_date(last_commit.get('date', ''))
        commit_msg = last_commit.get('message', 'No message')
        
        repo_health = health_map.get(full_name, {})
        ci_status = repo_health.get('ci_status', {}).get('status', 'unknown')
        dependabot_open = repo_health.get('dependabot', {}).get('open', 0)
        branch_protected = repo_health.get('branch_protection', {}).get('enabled', False)
        
        repo_audit = audit_map.get(full_name, {})
        audit_status = repo_audit.get('status', 'unknown')
        audit_action = repo_audit.get('recommended_action', 'none')
        audit_details = repo_audit.get('action_details', [])
        
        md += f'''### [{name}]({url}) (`{full_name}`)

- **Default Branch:** {default_branch}
- **Branches:** {repo.get('branches_count', 0)}
- **Open Issues:** {repo.get('open_issues_count', 0)}
- **Open PRs:** {repo.get('open_prs_count', 0)}

**Last Commit:** `{commit_sha}` by {commit_author} on {commit_date}
> {commit_msg}

**Health:**
- CI Status: {ci_status.upper()}
- Dependabot Alerts: {dependabot_open} open
- Branch Protection: {'✅ Enabled' if branch_protected else '❌ Disabled'}

**Local Audit:**
- Status: {audit_status.replace('_', ' ').title()}
- Action: {audit_action.replace('_', ' ').title() if audit_action != 'none' else 'None needed'}
'''
        
        if audit_details:
            md += '\n- Details:\n'
            for detail in audit_details:
                md += f'  - {detail}\n'
        
        md += '\n---\n\n'
    
    # Vercel section
    if vercel and vercel.get('deployments'):
        md += '\n## Vercel Deployments\n\n'
        by_project = {}
        for d in vercel['deployments']:
            proj = d.get('project', 'unknown')
            by_project.setdefault(proj, []).append(d)
        
        for project, deployments in by_project.items():
            md += f'### {project}\n\n'
            for d in deployments[:5]:
                state = d.get('readyState', d.get('state', 'UNKNOWN'))
                url = d.get('url', '')
                created = format_date(d.get('createdAt', ''))
                commit = d.get('meta', {}).get('githubCommitSha', '')[:7]
                md += f'- **{state}** - {created} - `{commit}` - https://{url}\n'
            md += '\n'
    
    # Audit summary section
    if audit and audit.get('summary'):
        md += '\n## Local Audit Summary\n\n'
        summary = audit['summary']
        md += f'''| Status | Count |
|--------|-------|
| Clean & Synced | {summary.get('clean_synced', 0)} |
| Missing Local Clone | {summary.get('missing', 0)} |
| Not a Git Repo | {summary.get('not_git_repo', 0)} |
| Behind Remote | {summary.get('behind_remote', 0)} |
| Ahead of Remote | {summary.get('ahead_local', 0)} |
| Diverged | {summary.get('diverged', 0)} |
| Uncommitted Changes | {summary.get('uncommitted_changes', 0)} |
| Errors | {summary.get('errors', 0)} |

'''
    
    return md


def main():
    parser = argparse.ArgumentParser(description='Generate dashboard and report')
    parser.add_argument('--inventory', required=True, help='Inventory JSON file')
    parser.add_argument('--health', required=True, help='Health JSON file')
    parser.add_argument('--vercel', required=True, help='Vercel JSON file')
    parser.add_argument('--audit', help='Audit JSON file (optional)')
    parser.add_argument('--output', required=True, help='Output HTML file')
    parser.add_argument('--report', help='Output Markdown report file')
    
    args = parser.parse_args()
    
    # Load data
    inventory = load_json(args.inventory)
    health = load_json(args.health)
    vercel = load_json(args.vercel)
    audit = load_json(args.audit) if args.audit else None
    
    if not inventory:
        print(f"Error: Could not load inventory from {args.inventory}")
        sys.exit(1)
    
    if not health:
        print(f"Warning: Could not load health from {args.health}")
        health = {}
    
    if not vercel:
        print(f"Warning: Could not load vercel from {args.vercel}")
        vercel = {}
    
    if args.audit and not audit:
        print(f"Warning: Could not load audit from {args.audit}")
        audit = None
    
    # Generate HTML dashboard
    html = generate_html_dashboard(inventory, health, vercel, audit)
    
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, 'w') as f:
        f.write(html)
    print(f"Dashboard saved to {args.output}")
    
    # Generate Markdown report
    if args.report:
        md = generate_markdown_report(inventory, health, vercel, audit)
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        with open(args.report, 'w') as f:
            f.write(md)
        print(f"Report saved to {args.report}")


if __name__ == '__main__':
    main()