#!/usr/bin/env python3
"""
Vercel Control CLI - Manage Vercel projects, deployments, and domains via API.
Uses VERCEL_TOKEN environment variable for authentication.
"""

import argparse
import json
import os
import sys
import requests
from typing import Dict, List, Any, Optional
from pathlib import Path


class VercelAPI:
    """Vercel API client."""
    
    BASE_URL = 'https://api.vercel.com'
    
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request to Vercel API."""
        url = f'{self.BASE_URL}{endpoint}'
        response = requests.request(method, url, headers=self.headers, **kwargs)
        
        if response.status_code >= 400:
            raise RuntimeError(f"Vercel API error {response.status_code}: {response.text}")
        
        return response.json() if response.content else {}
    
    def list_projects(self) -> List[Dict[str, Any]]:
        """List all projects."""
        return self._request('GET', '/v9/projects').get('projects', [])
    
    def get_project(self, project_id: str) -> Dict[str, Any]:
        """Get project details."""
        return self._request('GET', f'/v9/projects/{project_id}')
    
    def list_deployments(self, project_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """List deployments for a project."""
        params = {'limit': limit, 'projectId': project_id}
        return self._request('GET', '/v6/deployments', params=params).get('deployments', [])
    
    def get_deployment(self, deployment_id: str) -> Dict[str, Any]:
        """Get deployment details."""
        return self._request('GET', f'/v13/deployments/{deployment_id}')
    
    def create_deployment(self, project_id: str, files: List[Dict[str, Any]], 
                         target: str = 'production') -> Dict[str, Any]:
        """Create a new deployment."""
        data = {
            'projectId': project_id,
            'files': files,
            'target': target
        }
        return self._request('POST', '/v13/deployments', json=data)
    
    def rollback_deployment(self, project_id: str, deployment_id: str) -> Dict[str, Any]:
        """Rollback to a previous deployment."""
        data = {'deploymentId': deployment_id}
        return self._request('POST', f'/v9/projects/{project_id}/rollback', json=data)
    
    def list_domains(self, project_id: str) -> List[Dict[str, Any]]:
        """List domains for a project."""
        return self._request('GET', f'/v9/projects/{project_id}/domains').get('domains', [])
    
    def add_domain(self, project_id: str, domain: str) -> Dict[str, Any]:
        """Add a domain to a project."""
        data = {'domain': domain}
        return self._request('POST', f'/v9/projects/{project_id}/domains', json=data)
    
    def remove_domain(self, project_id: str, domain: str) -> Dict[str, Any]:
        """Remove a domain from a project."""
        return self._request('DELETE', f'/v9/projects/{project_id}/domains/{domain}')


def get_client() -> VercelAPI:
    """Get Vercel API client from environment."""
    token = os.environ.get('VERCEL_TOKEN')
    if not token:
        raise RuntimeError("VERCEL_TOKEN environment variable not set")
    return VercelAPI(token)


def cmd_list_projects(args):
    """List all Vercel projects."""
    client = get_client()
    projects = client.list_projects()
    
    if args.json:
        print(json.dumps(projects, indent=2))
    else:
        print(f"{'ID':<40} {'Name':<30} {'Framework':<15} {'Created'}")
        print("-" * 100)
        for p in projects:
            print(f"{p.get('id', ''):<40} {p.get('name', ''):<30} {p.get('framework', 'N/A'):<15} {p.get('createdAt', '')[:10]}")


def cmd_project_status(args):
    """Get project status and recent deployments."""
    client = get_client()
    
    # Find project by name or ID
    projects = client.list_projects()
    project = None
    for p in projects:
        if p['id'] == args.project or p['name'] == args.project:
            project = p
            break
    
    if not project:
        print(f"Project '{args.project}' not found", file=sys.stderr)
        sys.exit(1)
    
    deployments = client.list_deployments(project['id'], limit=args.limit)
    
    if args.json:
        print(json.dumps({
            'project': project,
            'deployments': deployments
        }, indent=2))
    else:
        print(f"Project: {project['name']} ({project['id']})")
        print(f"Framework: {project.get('framework', 'N/A')}")
        print(f"Created: {project.get('createdAt', '')[:19].replace('T', ' ')}")
        print(f"\nRecent Deployments (limit {args.limit}):")
        print(f"{'ID':<25} {'State':<12} {'URL':<50} {'Created'}")
        print("-" * 110)
        for d in deployments:
            url = d.get('url', '')
            if url:
                url = f"https://{url}"
            print(f"{d.get('uid', ''):<25} {d.get('readyState', ''):<12} {url:<50} {d.get('createdAt', '')[:19].replace('T', ' ')}")


def cmd_deploy(args):
    """Deploy a project (placeholder - requires file preparation)."""
    print("Deploy functionality requires file preparation.")
    print("Use Vercel CLI or GitHub integration for actual deployments.")
    print(f"Project: {args.project}")
    print(f"Target: {args.target}")
    sys.exit(1)


def cmd_rollback(args):
    """Rollback to a previous deployment."""
    client = get_client()
    
    # Find project
    projects = client.list_projects()
    project = None
    for p in projects:
        if p['id'] == args.project or p['name'] == args.project:
            project = p
            break
    
    if not project:
        print(f"Project '{args.project}' not found", file=sys.stderr)
        sys.exit(1)
    
    result = client.rollback_deployment(project['id'], args.deployment_id)
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Rollback initiated for project {project['name']}")
        print(f"Deployment: {args.deployment_id}")
        print(f"Status: {result.get('readyState', 'unknown')}")


def cmd_list_domains(args):
    """List domains for a project."""
    client = get_client()
    
    # Find project
    projects = client.list_projects()
    project = None
    for p in projects:
        if p['id'] == args.project or p['name'] == args.project:
            project = p
            break
    
    if not project:
        print(f"Project '{args.project}' not found", file=sys.stderr)
        sys.exit(1)
    
    domains = client.list_domains(project['id'])
    
    if args.json:
        print(json.dumps(domains, indent=2))
    else:
        print(f"Domains for {project['name']}:")
        print(f"{'Domain':<50} {'Verified':<10} {'Type'}")
        print("-" * 80)
        for d in domains:
            print(f"{d.get('name', ''):<50} {str(d.get('verified', False)):<10} {d.get('type', '')}")


def main():
    parser = argparse.ArgumentParser(description='Vercel Control CLI')
    parser.add_argument('--json', action='store_true', help='Output as JSON')
    subparsers = parser.add_subparsers(dest='command', required=True)
    
    # list-projects
    subparsers.add_parser('list-projects', help='List all Vercel projects')
    
    # project-status
    p_status = subparsers.add_parser('status', help='Get project status and deployments')
    p_status.add_argument('project', help='Project name or ID')
    p_status.add_argument('-l', '--limit', type=int, default=20, help='Limit deployments')
    
    # deploy
    p_deploy = subparsers.add_parser('deploy', help='Deploy project (placeholder)')
    p_deploy.add_argument('project', help='Project name or ID')
    p_deploy.add_argument('--target', choices=['production', 'preview'], default='preview')
    
    # rollback
    p_rollback = subparsers.add_parser('rollback', help='Rollback to previous deployment')
    p_rollback.add_argument('project', help='Project name or ID')
    p_rollback.add_argument('deployment_id', help='Deployment UID to rollback to')
    
    # list-domains
    p_domains = subparsers.add_parser('domains', help='List domains for a project')
    p_domains.add_argument('project', help='Project name or ID')
    
    args = parser.parse_args()
    
    try:
        if args.command == 'list-projects':
            cmd_list_projects(args)
        elif args.command == 'status':
            cmd_project_status(args)
        elif args.command == 'deploy':
            cmd_deploy(args)
        elif args.command == 'rollback':
            cmd_rollback(args)
        elif args.command == 'domains':
            cmd_list_domains(args)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()