"""Compatibility entry for radial_tangential distortion rings."""
if __package__:
    from . import distortion_ring
else:
    import distortion_ring

MODEL = 'radial_tangential'


def parse_calibration_file(file_path):
    return distortion_ring.parse_calibration(file_path, MODEL)


def visualize_distortion(cam_name, cam_params, common_params, output_dir="."):
    return distortion_ring.visualize(cam_name, cam_params, common_params, output_dir, MODEL)


def main():
    distortion_ring.run(MODEL)


if __name__ == "__main__":
    main()
