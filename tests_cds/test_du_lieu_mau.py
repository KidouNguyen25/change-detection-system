"""Test sample data and sample job runner."""

import os
import pytest
from pathlib import Path

SAMPLE_DIR = Path(__file__).parent.parent / 'du-lieu-mau'


def test_sample_directories_exist():
    """Test that sample data directories exist."""
    assert (SAMPLE_DIR / 'uav').exists(), 'uav directory missing'
    assert (SAMPLE_DIR / 'flycam').exists(), 'flycam directory missing'
    assert (SAMPLE_DIR / 'sentinel2').exists(), 'sentinel2 directory missing'


def test_uav_sample_images():
    """Test UAV sample GeoTIFF images exist and are valid."""
    before_path = Path(__file__).parent.parent / 'du-lieu-mau' / 'uav' / 'before.tif'
    after_path = Path(__file__).parent.parent / 'du-lieu-mau' / 'uav' / 'after.tif'
    
    assert before_path.exists(), 'before.tif missing'
    assert after_path.exists(), 'after.tif missing'
    
    # Verify they're valid GeoTIFFs
    import rasterio
    with rasterio.open(before_path) as src:
        assert src.width == 100
        assert src.height == 100
        assert src.count == 3
        assert src.crs.to_epsg() == 32648
    
    with rasterio.open(after_path) as src:
        assert src.width == 100
        assert src.height == 100
        assert src.count == 3
        assert src.crs.to_epsg() == 32648


def test_flycam_sample_images():
    """Test Flycam sample JPEG images exist and are valid."""
    flycam_dir = Path(__file__).parent.parent / 'du-lieu-mau' / 'flycam'
    expected = ['image1.jpg', 'image2.jpg', 'image3.jpg']
    
    for fname in expected:
        fpath = Path(__file__).parent.parent / 'du-lieu-mau' / 'flycam' / fname
        assert fpath.exists(), f'{fname} missing'
        
        # Verify valid JPEG
        from PIL import Image
        with Image.open(fpath) as img:
            assert img.format == 'JPEG'
            assert img.width == 800
            assert img.height == 600
            assert img.mode == 'RGB'


def test_sentinel2_sample_params():
    """Test Sentinel-2 sample parameter files exist and are valid JSON."""
    sentinel2_dir = Path(__file__).parent.parent / 'du-lieu-mau' / 'sentinel2'
    
    for fname in ['sample_params_target_date.json', 'sample_params_explicit_pair.json', 'sample_aoi.geojson']:
        fpath = Path(__file__).parent.parent / 'du-lieu-mau' / 'sentinel2' / fname
        assert fpath.exists(), f'{fname} missing'
        
        import json
        with open(fpath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            assert data is not None


def test_sentinel2_aoi_valid():
    """Test AOI GeoJSON is valid."""
    import json
    aoi_path = Path(__file__).parent.parent / 'du-lieu-mau' / 'sentinel2' / 'sample_aoi.geojson'
    with open(aoi_path, 'r', encoding='utf-8') as f:
        aoi = json.load(f)
    
    assert aoi['type'] == 'Feature'
    assert aoi['geometry']['type'] == 'Polygon'
    coords = aoi['geometry']['coordinates'][0]
    assert len(coords) >= 4  # Closed polygon
    # Check coordinates are in Thai Binh area (approx 106.5, 20.5)
    for lon, lat in coords:
        assert 106 <= lon <= 107
        assert 20 <= lat <= 21


def test_sentinel2_params_target_date():
    """Test target date mode params."""
    import json
    fpath = Path(__file__).parent.parent / 'du-lieu-mau' / 'sentinel2' / 'sample_params_target_date.json'
    with open(fpath, 'r', encoding='utf-8') as f:
        params = json.load(f)
    
    assert 'target_date' in params
    assert 'aoi' in params
    assert 'cloud_threshold' in params
    assert params['cloud_threshold'] == 20.0


def test_sentinel2_params_explicit():
    """Test explicit pair params."""
    import json
    fpath = Path(__file__).parent.parent / 'du-lieu-mau' / 'sentinel2' / 'sample_params_explicit_pair.json'
    with open(fpath, 'r', encoding='utf-8') as f:
        params = json.load(f)
    
    assert 'before_date' in params
    assert 'after_date' in params
    assert 'before_scene_id' in params
    assert 'after_scene_id' in params
    assert 'aoi' in params
    assert 'cloud_threshold' in params
    assert params['cloud_threshold'] == 20.0


def test_run_sample_script_exists():
    """Test that run_sample_jobs.py script exists."""
    script_path = Path(__file__).parent.parent / 'du-lieu-mau' / 'run_sample_jobs.py'
    assert script_path.exists(), 'run_sample_jobs.py missing'


def test_readme_exists():
    """Test that README.md exists in sample data directory."""
    readme_path = Path(__file__).parent.parent / 'du-lieu-mau' / 'README.md'
    assert readme_path.exists(), 'README.md missing in du-lieu-mau'
    
    with open(readme_path, 'r', encoding='utf-8') as f:
        content = f.read()
        assert 'UAV' in content
        assert 'Flycam' in content
        assert 'Sentinel-2' in content
        assert 'run_sample_jobs.py' in content


def test_data_size_under_limit():
    """Test total sample data size is under 5 MB."""
    import os
    total_size = 0
    for root, dirs, files in os.walk(Path(__file__).parent.parent / 'du-lieu-mau'):
        for f in files:
            fpath = os.path.join(root, f)
            total_size += os.path.getsize(fpath)
    
    # Should be under 5 MB
    assert total_size < 5 * 1024 * 1024, f'Sample data too large: {total_size / 1024 / 1024:.2f} MB'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])