"""FPI temperature sensor: inference package (ring centre, profiles, Model B, physics, rendering)."""
from .centre import IMG, FIELD_R_PX, PIX_MM, field_mask, estimate_centre, radial_profile
from .dataset import normalize_field, scale_scalars, LAMBDA_RANGE_NM, FOCAL_RANGE_MM
from .models import ProfileNet, ProfileFrontend, n_params
from .postprocess import postprocess, rings_across_field, window_C, unwrap_to_window
from .predictor import Predictor
from .render import render_reference
from . import physics
