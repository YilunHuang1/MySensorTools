"""Estimate motion blur using uniform pixels per degree and local angular velocity."""
import argparse
import math


def calculate_pixel_density(resolution_h, hfov_degrees):
    if not all(math.isfinite(v) and v > 0 for v in (resolution_h, hfov_degrees)):
        raise ValueError('resolution and horizontal field of view must be finite and positive')
    return resolution_h / hfov_degrees


def image_speed(resolution_h, hfov_degrees, object_distance_m, relative_speed_mps,
                is_rotational, angular_velocity_dps):
    density = calculate_pixel_density(resolution_h, hfov_degrees)
    if not is_rotational:
        if not math.isfinite(object_distance_m) or object_distance_m <= 0:
            raise ValueError('linear motion requires a finite positive distance')
        angular_velocity_dps = math.degrees(relative_speed_mps / object_distance_m)
    if not math.isfinite(angular_velocity_dps):
        raise ValueError('speed must be finite')
    return abs(angular_velocity_dps) * density


def calculate_motion_blur(resolution_h, hfov_degrees, object_distance_m, relative_speed_mps,
                          exposure_time_s, is_rotational=False, angular_velocity_dps=0):
    """Return blur length in pixels, independent of motion direction."""
    if not math.isfinite(exposure_time_s) or exposure_time_s < 0:
        raise ValueError('exposure time must be finite and nonnegative')
    return exposure_time_s * image_speed(resolution_h, hfov_degrees, object_distance_m,
                                         relative_speed_mps, is_rotational, angular_velocity_dps)


def calculate_max_exposure_time(resolution_h, hfov_degrees, object_distance_m, relative_speed_mps,
                                max_blur_pixels, is_rotational=False, angular_velocity_dps=0):
    """Return seconds. Stationary subjects impose no motion-based exposure limit."""
    if not math.isfinite(max_blur_pixels) or max_blur_pixels < 0:
        raise ValueError('blur limit must be finite and nonnegative')
    speed = image_speed(resolution_h, hfov_degrees, object_distance_m, relative_speed_mps,
                        is_rotational, angular_velocity_dps)
    return max_blur_pixels / speed if speed else math.inf


def main():
    parser = argparse.ArgumentParser(description=__doc__ + ' Without a speed, runs the original example scenarios.')
    parser.add_argument('--width', type=int, default=1920, help='Horizontal pixels (default 1920)')
    parser.add_argument('--hfov', type=float, default=96.8, help='Horizontal degrees (default 96.8)')
    motion = parser.add_mutually_exclusive_group()
    motion.add_argument('--angular-speed-dps', type=float)
    motion.add_argument('--speed-mps', type=float, help='Transverse linear speed, requires --distance-m')
    parser.add_argument('--distance-m', type=float)
    parser.add_argument('--exposure-ms', type=float, default=30)
    parser.add_argument('--max-blur-px', type=float, default=10)
    args = parser.parse_args()
    if (args.speed_mps is None) != (args.distance_m is None):
        parser.error('provide --speed-mps and --distance-m together')
    if args.speed_mps is not None:
        scenarios = [(args.distance_m, args.speed_mps, None)]
    elif args.angular_speed_dps is not None:
        scenarios = [(0, 0, args.angular_speed_dps)]
    else:
        scenarios = [(0, 0, 229.18), *((distance, 1, None) for distance in (1, 2, 3, 5))]
    print(f'{args.width} px, HFOV {args.hfov:g}°, exposure {args.exposure_ms:g} ms, limit {args.max_blur_px:g} px')
    for distance, speed, angular in scenarios:
        options = dict(is_rotational=angular is not None, angular_velocity_dps=angular)
        scene = f'{angular:g}°/s' if angular is not None else f'{speed:g} m/s at {distance:g} m'
        try:
            blur = calculate_motion_blur(args.width, args.hfov, distance, speed, args.exposure_ms / 1000, **options)
            limit = calculate_max_exposure_time(args.width, args.hfov, distance, speed, args.max_blur_px, **options)
        except ValueError as error:
            parser.error(str(error))
        print(f'{scene} -> blur {blur:.3f} px, max exposure {limit * 1000:.3f} ms')


if __name__ == '__main__':
    main()
