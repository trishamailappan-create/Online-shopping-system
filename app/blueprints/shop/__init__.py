"""Storefront blueprint (home, product listing, product details)."""

from flask import Blueprint, jsonify

shop_bp = Blueprint("shop", __name__)


@shop_bp.route("/")
def index():
    return jsonify(
        {
            "app": "NavaKart",
            "phase": 1,
            "message": "Architecture initialized. Database and UI will be added in Phases 2 and 3.",
        }
    )
