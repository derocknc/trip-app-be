import requests
from flask import Blueprint, request, jsonify
from models import db, Household, Person
from services.marketplace import search_plans

households_bp = Blueprint("households", __name__)


@households_bp.route("/api/households", methods=["POST"])
def create_household():
    data = request.get_json(force=True)

    # Validation
    if not data.get("income"):
        return jsonify({"error": "income is required"}), 400
    if not data.get("people") or len(data["people"]) == 0:
        return jsonify({"error": "at least one person is required"}), 400
    if not data.get("state") or not data.get("zipcode"):
        return jsonify({"error": "state and zipcode are required"}), 400
    for p in data["people"]:
        if not p.get("age") and not p.get("dob"):
            return jsonify({"error": "each person needs age or dob"}), 400

    # Persist to DB
    household = Household(
        income                = float(data["income"]),
        has_married_couple    = data.get("has_married_couple", False),
        effective_date        = data.get("effective_date"),
        unemployment_received = data.get("unemployment_received"),
        state                 = data["state"],
        zipcode               = data["zipcode"],
        market                = data.get("market", "Individual"),
        year                  = int(data.get("year", 2024)),
    )
    db.session.add(household)

    for p in data["people"]:
        person = Person(
            household         = household,
            age               = p.get("age"),
            dob               = p.get("dob"),
            gender            = p.get("gender", "Male"),
            relationship      = p.get("relationship", "Self"),
            uses_tobacco      = p.get("uses_tobacco", False),
            is_pregnant       = p.get("is_pregnant", False),
            has_mec           = p.get("has_mec", False),
            is_parent         = p.get("is_parent", False),
            utilization_level = p.get("utilization_level", "Medium"),
        )
        db.session.add(person)

    db.session.commit()

    # Build Marketplace API payload
    people_payload = []
    for p in data["people"]:
        person_dict = {
            "gender":            p.get("gender", "Male"),
            "relationship":      p.get("relationship", "Self"),
            "uses_tobacco":      p.get("uses_tobacco", False),
            "is_pregnant":       p.get("is_pregnant", False),
            "has_mec":           p.get("has_mec", False),
            "is_parent":         p.get("is_parent", False),
            "utilization_level": p.get("utilization_level", "Medium"),
        }
        if p.get("dob"):
            person_dict["dob"] = p["dob"]
        else:
            person_dict["age"] = int(p["age"])
        people_payload.append(person_dict)

    household_payload = {
        "income": float(data["income"]),
        "people": people_payload,
    }
    if data.get("has_married_couple"):
        household_payload["has_married_couple"] = data["has_married_couple"]
    if data.get("effective_date"):
        household_payload["effective_date"] = data["effective_date"]
    unemployment = data.get("unemployment_received")
    if unemployment and unemployment != "None":
        household_payload["unemployment_received"] = unemployment

    # Call Marketplace API
    try:
        result = search_plans(
            household = household_payload,
            state     = data["state"],
            zipcode   = data["zipcode"],
            market    = data.get("market", "Individual"),
            year      = int(data.get("year", 2024)),
        )
    except (requests.HTTPError, ValueError) as e:
        return jsonify({"error": "Marketplace API error", "detail": str(e)}), 502
    except requests.Timeout:
        return jsonify({"error": "Marketplace API timed out"}), 504
    except Exception as e:
        return jsonify({"error": "Unexpected error", "detail": str(e)}), 500

    return jsonify({
        "household_id": household.id,
        "plans":        result.get("plans", []),
        "total":        result.get("total", 0),
    }), 201
