#!/usr/bin/env python3
"""
Collect repository inventory data via GitHub API using gh CLI.
Outputs JSON with repository details: branches, last commit, issues, PRs.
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


def get_repo_info(owner_repo: str) -> Dict[str, Any]:
    """Get basic repository information."""
    result = run_gh_command([
        'repo', 'view', owner_repo,
        '--json', 'name,owner,defaultBranchRef,createdAt,updatedAt,description,url'
    ])
    return result


def get_branches(owner_repo: str) -> List[Dict[str, Any]]:
    """Get all branches for a repository."""
    result = run_gh_command([
        'api', f'/repos/{owner_repo}/branches',
        '--paginate', '--json', 'name,commit'
    ])
    return result


def get_last_commit(owner_repo: str, branch: str = None) -> Dict[str, Any]:
    """Get the last commit on default branch."""
    ref = branch or 'HEAD'
    result = run_gh_command([
        'api', f'/repos/{owner_repo}/commits/{ref}',
        '--json', 'sha,author,committer,message,parents'
    ])
    return result


def get_issues(owner_repo: str, state: str = 'open') -> List[Dict[str, Any]]:
    """Get issues for a repository."""
    result = run_gh_command([
        'issue', 'list', '--repo', owner_repo,
        '--state', state,
        '--limit', '100',
        '--json', 'number,title,state,author,labels,createdAt,updatedAt,url'
    ])
    return result


def get_pull_requests(owner_repo: str, state: str = 'open') -> List[Dict[str, Any]]:
    """Get pull requests for a repository."""
    result = run_gh_command([
        'pr', 'list', '--repo', owner_repo,
        '--state', state,
        '--limit', '100',
        '--json', 'number,title,state,author,labels,createdAt,updatedAt,url,baseRefName,headRefName'
    ])
    return result


def collect_repository_inventory(owner_repo: str) -> Dict[str, Any]:
    """Collect complete inventory for a single repository."""
    print(f"Collecting inventory for {owner_repo}...")
    
    # Basic repo info
    repo_info = get_repo_info(owner_repo)
    default_branch = repo_info.get('defaultBranchRef', {}).get('name', 'main')
    
    # Branches
    branches = get_branches(owner_repo)
    
    # Last commit
    last_commit = get_last_commit(owner_repo, default_branch)
    
    # Issues
    open_issues = get_issues(owner_repo, 'open')
    closed_issues = get_issues(owner_repo, 'closed')
    
    # Pull Requests
    open_prs = get_pull_requests(owner_repo, 'open')
    closed_prs = get_pull_requests(owner_repo, 'closed')
    
    return {
        'full_name': owner_repo,
        'name': repo_info.get('name'),
        'owner': repo_info.get('owner', {}).get('login'),
        'description': repo_info.get('description'),
        'url': repo_info.get('url'),
        'default_branch': default_branch,
        'created_at': repo_info.get('createdAt'),
        'updated_at': repo_info.get('updatedAt'),
        'branches_count': len(branches),
        'branches': [b['name'] for b in branches[:20]],  # Limit to 20
        'last_commit': {
            'sha': last_commit.get('sha'),
            'author': last_commit.get('author', {}).get('name'),
            'date': last_commit.get('author', {}).get('date'),
            'message': last_commit.get('message', '').split('\n')[0]
        },
        'open_issues_count': len(open_issues),
        'open_issues': [
            {
                'number': i['number'],
                'title': i['title'],
                'author': i['author']['login'] if i.get('author') else 'unknown',
                'labels': [l['name'] for l in i.get('labels', [])],
                'created_at': i['createdAt'],
                'url': i['url']
            }
            for i in open_issues[:10]  # Limit to 10
        ],
        'closed_issues_count': len(closed_issues),
        'open_prs_count': len(open_prs),
        'open_prs': [
            {
                'number': pr['number'],
                'title': pr['title'],
                'author': pr['author']['login'] if pr.get('author') else 'unknown',
                'labels': [l['name'] for l in pr.get('labels', [])],
                'base_branch': pr.get('baseRefName'),
                'head_branch': pr.get('headRefName'),
                'created_at': pr['createdAt'],
                'url': pr['url']
            }
            for pr in open_prs[:10]  # Limit to 10
        ],
        'closed_prs_count': len(closed_prs)
    }


def main():
    parser = argparse.ArgumentParser(description='Collect GitHub repository inventory')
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
        repos = [r['full_name'] for r in config.get('repositories', []) if r.get('type') == 'github']
    
    if not repos:
        print("No repositories to process")
        sys.exit(1)
    
    print(f"Processing {len(repos)} repositories: {', '.join(repos)}")
    
    # Collect inventory for each repo
    inventory = {
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'repositories': []
    }
    
    for repo in repos:
        try:
            repo_data = collect_repository_inventory(repo)
            inventory['repositories'].append(repo_data)
            print(f"  ✓ {repo}")
        except Exception as e:
            print(f"  ✗ {repo}: {e}")
            inventory['repositories'].append({
                'full_name': repo,
                'error': str(e)
            })
    
    # Ensure output directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    
    # Write output
    with open(args.output, 'w') as f:
        json.dump(inventory, f, indent=2)
    
    print(f"\nInventory saved to {args.output}")
    print(f"Total repositories: {len(inventory['repositories'])}")


if __name__ == '__main__':
    main()