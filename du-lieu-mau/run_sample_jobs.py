#!/usr/bin/env python3
"""
Script to run sample UAV and Flycam jobs via API.
This script demonstrates how to use the CDS API with sample data.
No Earth Engine key required.
"""

import os
import sys
import time
import json
import requests
from pathlib import Path

# Configuration
BASE_URL = os.environ.get('CDS_BASE_URL', 'http://127.0.0.1:8765')
SAMPLE_DIR = Path(__file__).parent

# Sample credentials (create a test user first)
TEST_USER = os.environ.get('CDS_TEST_USER', 'test_user')
TEST_PASS = os.environ.get('CDS_TEST_PASS', 'test_pass_123')

def login(base_url, username, password):
    """Login and return session cookie."""
    resp = requests.post(f'{base_url}/api/auth/login', 
                        json={'username': username, 'password': password})
    if resp.status_code != 200:
        raise Exception(f'Login failed: {resp.text}')
    return resp.cookies.get('cds_session')

def create_job(base_url, cookie, job_type, name, params, metadata=None):
    """Create a new job."""
    resp = requests.post(f'{BASE_URL}/api/jobs',
                        json={'job_type': job_type, 'name': name, 'params': params, 'metadata': metadata or {}},
                        cookies={'cds_session': cookie})
    if resp.status_code != 201:
        raise Exception(f'Create job failed: {resp.text}')
    return resp.json()['job']['job_id']

def upload_image(base_url, cookie, job_id, role, file_path):
    """Upload an image for a job."""
    with open(file_path, 'rb') as f:
        files = {'file': (os.path.basename(file_path), f, 'image/tiff' if file_path.endswith('.tif') else 'image/jpeg')}
        headers = {'X-File-Name': os.path.basename(file_path)}
        resp = requests.put(f'{BASE_URL}/api/jobs/{job_id}/images/{role}',
                           files=files, headers=headers, cookies={'cds_session': cookie})
    if resp.status_code != 200:
        raise Exception(f'Upload failed: {resp.text}')
    return resp.json()

def submit_job(base_url, cookie, job_id):
    """Submit job for processing."""
    resp = requests.post(f'{BASE_URL}/api/jobs/{job_id}/submit', cookies={'cds_session': cookie})
    if resp.status_code != 200:
        raise Exception(f'Submit failed: {resp.text}')
    return resp.json()

def wait_for_job(base_url, cookie, job_id, timeout=300):
    """Wait for job to complete."""
    start = time.time()
    while time.time() - start < timeout:
        resp = requests.get(f'{BASE_URL}/api/jobs/{job_id}', cookies={'cds_session': cookie})
        if resp.status_code != 200:
            raise Exception(f'Get job failed: {resp.text}')
        job = resp.json()['job']
        status = job['status']
        print(f'  Job {job_id[:8]}... status: {status} ({job.get("progress", 0)*100:.0f}%)')
        if status in ('done', 'failed'):
            return job
        time.sleep(3)
    raise TimeoutError(f'Job timed out after {timeout}s')

def download_results(base_url, cookie, job_id, output_dir):
    """Download all result files for a job."""
    resp = requests.get(f'{BASE_URL}/api/jobs/{job_id}', cookies={'cds_session': cookie})
    if resp.status_code != 200:
        raise Exception(f'Get job failed: {resp.text}')
    job = resp.json()['job']
    files = job.get('files', [])
    for fname in files:
        resp = requests.get(f'{BASE_URL}/api/jobs/{job_id}/files/{fname}', cookies={'cds_session': cookie})
        if resp.status_code == 200:
            out_path = Path(output_dir) / fname
            out_path.write_bytes(resp.content)
            print(f'  Downloaded: {fname} ({len(resp.content)} bytes)')

def run_uav_sample(base_url, cookie):
    """Run a sample UAV job with before/after GeoTIFFs."""
    print('\n=== Running UAV Sample Job ===')
    
    # Create job
    params = {'min_area_m2': 50}
    metadata = {
        'area_name': 'Thai Thuy Sample',
        'province_id': '34',
        'district_id': '3401',
        'captured_before': '2025-11-01',
        'captured_after': '2026-01-15',
        'operator_name': 'Sample Operator',
        'organization': 'Sample Org',
        'note': 'Sample UAV job with synthetic data'
    }
    job_id = create_job(BASE_URL, cookie, 'uav', 'UAV Sample - Thai Thuy', params, metadata)
    print(f'Created UAV job: {job_id}')
    
    # Upload before/after images
    sample_dir = Path(__file__).parent / 'uav'
    upload_image(BASE_URL, cookie, job_id, 'before', str(Path(__file__).parent / 'uav' / 'before.tif'))
    print('  Uploaded before.tif')
    upload_image(BASE_URL, cookie, job_id, 'after', str(Path(__file__).parent / 'uav' / 'after.tif'))
    print('  Uploaded after.tif')
    
    # Submit
    submit_job(BASE_URL, cookie, job_id)
    print('  Submitted job')
    
    # Wait for completion
    job = wait_for_job(BASE_URL, cookie, job_id)
    
    if job['status'] == 'done':
        print('  Job completed successfully!')
        # Download results
        out_dir = Path(__file__).parent / 'results' / f'uav_{job_id[:8]}'
        out_dir.mkdir(parents=True, exist_ok=True)
        download_results(BASE_URL, cookie, job_id, out_dir)
        print(f'  Results saved to {out_dir}')
    else:
        print(f'  Job failed: {job.get("message", "Unknown error")}')
    
    return job

def run_flycam_sample(base_url, cookie):
    """Run a sample Flycam job with multiple images."""
    print('\n=== Running Flycam Sample Job ===')
    
    params = {'min_pixels': 100}
    metadata = {
        'area_name': 'Thai Thuy Flycam Sample',
        'province_id': '34',
        'district_id': '3401',
        'captured_before': '2026-01-15',
        'operator_name': 'Sample Operator',
        'organization': 'Sample Org',
        'note': 'Sample Flycam job with synthetic images'
    }
    job_id = create_job(BASE_URL, cookie, 'flycam', 'Flycam Sample - Thai Thuy', params, metadata)
    print(f'Created Flycam job: {job_id}')
    
    # Upload images
    sample_dir = Path(__file__).parent / 'flycam'
    for i, fname in enumerate(['image1.jpg', 'image2.jpg', 'image3.jpg'], 1):
        upload_image(BASE_URL, cookie, job_id, str(i), str(Path(__file__).parent / 'flycam' / fname))
        print(f'  Uploaded {fname}')
    
    # Submit
    submit_job(BASE_URL, cookie, job_id)
    print('  Submitted job')
    
    # Wait for completion
    job = wait_for_job(BASE_URL, cookie, job_id)
    
    if job['status'] == 'done':
        print('  Job completed successfully!')
        out_dir = Path(__file__).parent / 'results' / f'flycam_{job_id[:8]}'
        out_dir.mkdir(parents=True, exist_ok=True)
        download_results(BASE_URL, cookie, job_id, out_dir)
        print(f'  Results saved to {out_dir}')
    else:
        print(f'  Job failed: {job.get("message", "Unknown error")}')
    
    return job

def main():
    print('=== CDS Sample Job Runner ===')
    print(f'Base URL: {BASE_URL}')
    
    # Check if server is running
    try:
        resp = requests.get(f'{BASE_URL}/api/health', timeout=5)
        if resp.status_code != 200:
            print(f'Server health check failed: {resp.status_code}')
            sys.exit(1)
        print('Server is healthy')
    except Exception as e:
        print(f'Cannot connect to server: {e}')
        print('Make sure the server is running at', BASE_URL)
        sys.exit(1)
    
    # Create test user if not exists, then login
    print('Logging in...')
    try:
        cookie = login(BASE_URL, 'test_user', 'test_pass_123')
    except:
        # Try to create user
        import uuid
        from argon2 import PasswordHasher
        from cds.db import connect
        ph = PasswordHasher()
        uname = f'test_user_{uuid.uuid4().hex[:8]}'
        with connect() as conn:
            conn.execute(
                'INSERT INTO users (username, password_hash, display_name, role, is_active) VALUES (%s, %s, %s, %s, true)',
                (uname, ph.hash('test_pass_123'), 'Test User', 'user')
            )
        cookie = login(BASE_URL, uname, 'test_pass_123')
    print('Logged in successfully')
    
    # Run samples
    run_uav_sample(BASE_URL, cookie)
    run_flycam_sample(BASE_URL, cookie)
    
    print('\n=== All sample jobs completed ===')

if __name__ == '__main__':
    main()