from flask import Flask, render_template, request, redirect, url_for, flash
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret")  # change for prod
# Provide your MongoDB connection string in MONGO_URI (Atlas or local)
app.config["MONGO_URI"] = os.environ.get("MONGO_URI", "mongodb://localhost:27017/flaskapp")

mongo = PyMongo(app)
services_coll = mongo.db.services #type: ignore

# Home - list services with optional search
@app.route("/")
def index():
    q = request.args.get("q", "")
    query = {"$text": {"$search": q}} if q else {}
    # if no text index, fallback to simple name regex
    try:
        services = list(services_coll.find(query).sort("created_at", -1))
    except Exception:
        services = list(services_coll.find({"name": {"$regex": q, "$options": "i"}}).sort("created_at", -1))
    return render_template("index.html", services=services, q=q)

# Show service
@app.route("/service/<id>")
def service_detail(id):
    svc = services_coll.find_one({"_id": ObjectId(id)})
    if not svc:
        flash("Service not found.", "warning")
        return redirect(url_for("index"))
    return render_template("service_detail.html", service=svc)

# Add new service - form
@app.route("/service/new", methods=["GET", "POST"])
def new_service():
    if request.method == "POST":
        data = {
            "name": request.form["name"].strip(),
            "category": request.form.get("category", "").strip(),
            "price": float(request.form.get("price") or 0),
            "description": request.form.get("description", "").strip(),
            "provider": request.form.get("provider", "").strip(),
            "location": request.form.get("location", "").strip()
            #"created_at": mongo.cx.server_info()["localTime"] if hasattr(mongo, "cx") else None
        }
        res = services_coll.insert_one(data)
        flash("Service added.", "success")
        return redirect(url_for("service_detail", id=str(res.inserted_id)))
    return render_template("service_form.html", action="Create", service={})

# Edit service
@app.route("/service/<id>/edit", methods=["GET", "POST"])
def edit_service(id):
    svc = services_coll.find_one({"_id": ObjectId(id)})
    if not svc:
        flash("Not found.", "warning")
        return redirect(url_for("index"))
    if request.method == "POST":
        update = {
            "name": request.form["name"].strip(),
            "category": request.form.get("category", "").strip(),
            "price": float(request.form.get("price") or 0),
            "description": request.form.get("description", "").strip(),
            "provider": request.form.get("provider", "").strip(),
            "location": request.form.get("location", "").strip()
        }
        services_coll.update_one({"_id": ObjectId(id)}, {"$set": update})
        flash("Service updated.", "success")
        return redirect(url_for("service_detail", id=id))
    return render_template("service_form.html", action="Edit", service=svc)

# Delete service
@app.route("/service/<id>/delete", methods=["POST"])
def delete_service(id):
    services_coll.delete_one({"_id": ObjectId(id)})
    flash("Service deleted.", "info")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
