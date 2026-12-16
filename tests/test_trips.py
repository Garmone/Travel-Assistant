import pytest

from tests.conftest import register

TRIP = {
    "title": "Lisbon long weekend",
    "destination": "Lisbon, Portugal",
    "start_date": "2027-03-12",
    "end_date": "2027-03-15",
}


@pytest.fixture
def ana(client):
    register(client, email="ana@example.com")
    return client


@pytest.fixture
def ben(make_client):
    other = make_client()
    register(other, email="ben@example.com")
    return other


def create_trip(client, **changes):
    response = client.post("/api/trips", json=TRIP | changes)
    assert response.status_code == 201, response.json()
    return response.json()


def field_errors(response) -> dict[str, str]:
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    return {field["field"]: field["message"] for field in body["fields"]}


def test_create_trip_fills_defaults(ana):
    trip = create_trip(ana)

    assert trip["title"] == "Lisbon long weekend"
    assert trip["travellers"] == 1
    assert trip["budget"] == "mid"
    assert trip["interests"] == ""
    assert trip["notes"] == ""
    assert {"id", "created_at", "updated_at"} <= trip.keys()
    assert "user_id" not in trip


def test_list_shows_only_own_trips_newest_first(ana, ben):
    first = create_trip(ana, title="First")
    second = create_trip(ana, title="Second")
    create_trip(ben, title="Ben's trip")

    trips = ana.get("/api/trips").json()

    assert [trip["id"] for trip in trips] == [second["id"], first["id"]]


def test_get_own_trip(ana):
    trip = create_trip(ana)

    assert ana.get(f"/api/trips/{trip['id']}").json() == trip


def test_missing_trip_is_404(ana):
    response = ana.get("/api/trips/9999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "trip_not_found"


@pytest.mark.parametrize(
    ("method", "body"),
    [("get", None), ("patch", {"title": "Hacked"}), ("delete", None)],
)
def test_other_users_trip_looks_like_it_does_not_exist(ana, ben, method, body):
    trip = create_trip(ana)

    kwargs = {"json": body} if body else {}
    response = getattr(ben, method)(f"/api/trips/{trip['id']}", **kwargs)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "trip_not_found"
    assert ana.get(f"/api/trips/{trip['id']}").json() == trip


def test_trips_need_login(client):
    assert client.get("/api/trips").status_code == 401
    assert client.post("/api/trips", json=TRIP).status_code == 401


def test_end_date_before_start_date_is_rejected(ana):
    response = ana.post("/api/trips", json=TRIP | {"end_date": "2027-03-11"})

    assert field_errors(response) == {"end_date": "The end date can't be before the start date."}


def test_trip_can_last_fourteen_days_but_not_fifteen(ana):
    create_trip(ana, start_date="2027-03-01", end_date="2027-03-14")

    response = ana.post(
        "/api/trips", json=TRIP | {"start_date": "2027-03-01", "end_date": "2027-03-15"}
    )

    assert field_errors(response) == {"end_date": "A trip can last at most 14 days."}


def test_one_day_trip_is_allowed(ana):
    create_trip(ana, start_date="2027-03-01", end_date="2027-03-01")


def test_invalid_fields_get_readable_messages(ana):
    response = ana.post(
        "/api/trips",
        json={"title": "   ", "start_date": "soon", "travellers": 0, "budget": "cheap"},
    )

    errors = field_errors(response)
    assert errors["title"] == "This field is required."
    assert errors["destination"] == "This field is required."
    assert errors["start_date"] == "Enter a valid date."
    assert errors["travellers"] == "Must be at least 1."
    assert errors["budget"] == "Choose one of: 'budget', 'mid' or 'luxury'."


def test_patch_changes_only_the_fields_sent(ana):
    trip = create_trip(ana, notes="Book the tram tour")

    response = ana.patch(f"/api/trips/{trip['id']}", json={"title": "Lisbon and Sintra"})

    assert response.status_code == 200
    updated = response.json()
    assert updated["title"] == "Lisbon and Sintra"
    assert updated["notes"] == "Book the tram tour"
    assert updated["destination"] == trip["destination"]


def test_patch_with_null_leaves_field_unchanged(ana):
    trip = create_trip(ana)

    response = ana.patch(f"/api/trips/{trip['id']}", json={"title": None})

    assert response.json()["title"] == trip["title"]


def test_patch_checks_dates_against_the_stored_ones(ana):
    trip = create_trip(ana)

    response = ana.patch(f"/api/trips/{trip['id']}", json={"end_date": "2027-03-01"})

    assert "end_date" in field_errors(response)
    assert ana.get(f"/api/trips/{trip['id']}").json()["end_date"] == trip["end_date"]


def test_delete_trip(ana):
    trip = create_trip(ana)

    response = ana.delete(f"/api/trips/{trip['id']}")

    assert response.status_code == 204
    assert ana.get(f"/api/trips/{trip['id']}").status_code == 404
    assert ana.get("/api/trips").json() == []
