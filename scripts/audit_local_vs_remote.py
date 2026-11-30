#!/usr/bin/env python3
"""
Audit local clones vs remote GitHub repositories.
Compares local git state with remote (origin/main) to detect:
- Missing local clones
- Outdated local repos (behind remote)
- Diverged local repos (different history)
- Repos with uncommitted changes

Generates data/local-audit.json with recommended actions.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional


def run_git_command(path: str, args: List[str]) -> subprocess.CompletedProcess:
    """Run git command in specified directory."""
    return subprocess.run(
        ['git'] + args,
        cwd=path,
        capture_output=True,
        text=True,
        timeout=30
    )


def run_gh_command(args: List[str]) -> Dict[str, Any]:
    """Run gh command and return parsed JSON."""
    cmd = ['gh'] + args + ['--json']
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise RuntimeError(f"gh command failed: {result.stderr}")
    return json.loads(result.stdout)


def get_remote_head_sha(owner_repo: str, branch: str = 'main') -> Optional[str]:
    """Get the latest commit SHA from remote branch."""
    try:
        result = run_gh_command([
            'api', f'/repos/{owner_repo}/git/ref/heads/{branch}',
            '--json', 'object'
        ])
        return result.get('object', {}).get('sha')
    except Exception:
        return None


def check_local_repo(local_path: str) -> Dict[str, Any]:
    """Check local git repository status."""
    path = Path(local_path)
    
    result = {
        'path': local_path,
        'exists': path.exists(),
        'is_git_repo': False,
        'current_branch': None,
        'local_head_sha': None,
        'remote_url': None,
        'is_clean': False,
        'uncommitted_changes': 0,
        'untracked_files': 0,
        'ahead_count': 0,
        'behind_count': 0,
        'diverged': False,
        'error': None
    }
    
    if not path.exists():
        result['error'] = 'Path does not exist'
        return result
    
    # Check if it's a git repo
    git_dir = path / '.git'
    if not git_dir.exists():
        result['error'] = 'Not a git repository (no .git directory)'
        return result
    
    result['is_git_repo'] = True
    
    # Get current branch
    branch_result = run_git_command(local_path, ['branch', '--show-current'])
    if branch_result.returncode == 0:
        result['current_branch'] = branch_result.stdout.strip()
    
    # Get local HEAD SHA
    head_result = run_git_command(local_path, ['rev-parse', 'HEAD'])
    if head_result.returncode == 0:
        result['local_head_sha'] = head_result.stdout.strip()
    
    # Get remote URL
    remote_result = run_git_command(local_path, ['remote', 'get-url', 'origin'])
    if remote_result.returncode == 0:
        result['remote_url'] = remote_result.stdout.strip()
    
    # Check working tree status
    status_result = run_git_command(local_path, ['status', '--porcelain'])
    if status_result.returncode == 0:
        lines = status_result.stdout.strip().split('\n') if status_result.stdout.strip() else []
        result['uncommitted_changes'] = len([l for l in lines if l and not l.startswith('??')])
        result['untracked_files'] = len([l for l in lines if l.startswith('??')])
        result['is_clean'] = len(lines) == 0
    
    # Get ahead/behind counts vs origin/main
    try:
        # Fetch latest from origin
        fetch_result = run_git_command(local_path, ['fetch', 'origin', '--quiet'])
        
        # Get ahead/behind
        rev_list_result = run_git_command(local_path, [
            'rev-list', '--left-right', '--count', 'HEAD...origin/main'
        ])
        if rev_list_result.returncode == 0:
            parts = rev_list_result.stdout.strip().split('\t')
            if len(parts) == 2:
                result['ahead_count'] = int(parts[0])
                result['behind_count'] = int(parts[1])
                result['diverged'] = result['ahead_count'] > 0 and result['behind_count'] > 0
    except Exception:
        pass
    
    return result


def audit_repositories(config_path: str) -> Dict[str, Any]:
    """Audit all repositories from config."""
    with open(config_path) as f:
        config = json.load(f)
    
    repos = config.get('repositories', [])
    github_repos = [r for r in repos if r.get('type') == 'github' and r.get('monitor', True)]
    
    audit_results = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'total_repos': len(github_repos),
        'summary': {
            'missing': 0,
            'not_git_repo': 0,
            'clean_synced': 0,
            'behind_remote': 0,
            'ahead_local': 0,
            'diverged': 0,
            'uncommitted_changes': 0,
            'errors': 0
        },
        'repositories': []
    }
    
    for repo in github_repos:
        full_name = repo['full_name']
        local_path = repo.get('local_path', '')
        default_branch = repo.get('default_branch', 'main')
        
        print(f"Auditing {full_name}...")
        
        # Check local repo
        local_status = check_local_repo(local_path)
        
        # Get remote HEAD SHA
        remote_sha = get_remote_head_sha(full_name, default_branch)
        
        # Determine status and recommended action
        status = 'unknown'
        action = 'none'
        action_details = []
        
        if not local_status['exists']:
            status = 'missing'
            action = 'clone'
            action_details.append(f'Local path does not exist: {local_path}')
            audit_results['summary']['missing'] += 1
        elif not local_status['is_git_repo']:
            status = 'not_git_repo'
            action = 'reclone'
            action_details.append('Path exists but is not a git repository')
            audit_results['summary']['not_git_repo'] += 1
        elif local_status['error']:
            status = 'error'
            action = 'investigate'
            action_details.append(local_status['error'])
            audit_results['summary']['errors'] += 1
        else:
            # Compare local vs remote
            local_sha = local_status['local_head_sha']
            
            if local_status['uncommitted_changes'] > 0 or local_status['untracked_files'] > 0:
                status = 'uncommitted_changes'
                action = 'commit_or_stash'
                audit_results['summary']['uncommitted_changes'] += 1
                if local_status['uncommitted_changes'] > 0:
                    action_details.append(f'{local_status["uncommitted_changes"]} uncommitted changes')
                if local_status['untracked_files'] > 0:
                    action_details.append(f'{local_status["untracked_files"]} untracked files')
            
            if local_status['diverged']:
                status = 'diverged'
                action = 'reclone_or_rebase'
                action_details.append(f'Diverged: {local_status["ahead_count"]} ahead, {local_status["behind_count"]} behind')
                audit_results['summary']['diverged'] += 1
            elif local_status['behind_count'] > 0:
                status = 'behind_remote'
                action = 'pull'
                action_details.append(f'{local_status["behind_count"]} commits behind remote')
                audit_results['summary']['behind_remote'] += 1
            elif local_status['ahead_count'] > 0:
                status = 'ahead_local'
                action = 'push'
                action_details.append(f'{local_status["ahead_count"]} commits ahead of remote')
                audit_results['summary']['ahead_local'] += 1
            elif local_status['is_clean'] and local_sha == remote_sha:
                status = 'clean_synced'
                action = 'none'
                audit_results['summary']['clean_synced'] += 1
            elif local_status['is_clean'] and local_sha != remote_sha:
                status = 'sha_mismatch'
                action = 'investigate'
                action_details.append(f'Local SHA ({local_sha[:7]}) != Remote SHA ({remote_sha[:7] if remote_sha else "unknown"})')
                audit_results['summary']['errors'] += 1
            else:
                status = 'unknown'
                action = 'investigate'
                audit_results['summary']['errors'] += 1
        
        repo_audit = {
            'full_name': full_name,
            'name': repo['name'],
            'local_path': local_path,
            'default_branch': default_branch,
            'local_status': local_status,
            'remote_head_sha': remote_sha,
            'status': status,
            'recommended_action': action,
            'action_details': action_details
        }
        
        audit_results['repositories'].append(repo_audit)
        
        # Print summary
        action_str = f" -> {action}"
        if action_details:
            action_str += f" ({'; '.join(action_details)})"
        print(f"  {status}{action_str}")
    
    return audit_results


def main():
    parser = argparse.ArgumentParser(description='Audit local clones vs remote GitHub repos')
    parser.add_argument('--config', default='config/repos.json', help='Config file path')
    parser.add_argument('--output', default='data/local-audit.json', help='Output JSON file path')
    parser.add_argument('--only-issues', action='store_true', help='Only show repos with issues')
    
    args = parser.parse_args()
    
    print(f"Loading config from {args.config}")
    audit_data = audit_repositories(args.config)
    
    # Ensure output directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    
    # Write output
    with open(args.output, 'w') as f:
        json.dump(audit_data, f, indent=2)
    
    print(f"\nAudit complete. Results saved to {args.output}")
    print(f"Summary: {audit_data['summary']}")
    
    # Print issues if requested
    if args.only_issues:
        print("\n--- Repositories needing attention ---")
        for repo in audit_data['repositories']:
            if repo['status'] != 'clean_synced':
                print(f"  {repo['full_name']}: {repo['status']} -> {repo['recommended_action']}")
                for detail in repo['action_details']:
                    print(f"    - {detail}")


if __name__ == '__main__':
    main()