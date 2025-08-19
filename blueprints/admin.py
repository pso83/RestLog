import os
from io import BytesIO
from flask import Blueprint, render_template, request, redirect, url_for, current_app, flash, send_file
from werkzeug.utils import secure_filename
import qrcode

from extensions import db
from models import Category, Product, Allergen, DiningTable

bp = Blueprint("admin", __name__, template_folder="../templates/admin")

# ---------- Categories ----------
@bp.get("/categories")
def categories_list():
    rows = Category.query.order_by(Category.position, Category.name).all()
    return render_template("admin/categories_list.html", rows=rows)

@bp.route("/categories/new", methods=["GET", "POST"])
@bp.route("/categories/<int:id>/edit", methods=["GET", "POST"])
def category_form(id=None):
    c = Category.query.get(id) if id else Category()
    if request.method == "POST":
        c.name = request.form["name"].strip()
        c.description = request.form.get("description")
        c.position = int(request.form.get("position", 0))
        c.is_active = "is_active" in request.form
        db.session.add(c)
        db.session.commit()
        return redirect(url_for("admin.categories_list"))
    return render_template("admin/category_form.html", c=c)

# ---------- Products ----------
def _allowed(filename):
    ext = filename.rsplit(".", 1)[-1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]

@bp.get("/products")
def products_list():
    rows = Product.query.order_by(Product.id.desc()).all()
    cats = Category.query.order_by(Category.name).all()
    return render_template("admin/products_list.html", rows=rows, cats=cats)

@bp.route("/products/new", methods=["GET", "POST"])
@bp.route("/products/<int:id>/edit", methods=["GET", "POST"])
def product_form(id=None):
    p = Product.query.get(id) if id else Product()
    categories = Category.query.order_by(Category.name).all()
    allergens = Allergen.query.order_by(Allergen.label).all()

    if request.method == "POST":
        p.name = request.form["name"].strip()
        p.description = request.form.get("description")
        p.category_id = int(request.form["category_id"])
        price_eur = float(request.form.get("price_eur", "0").replace(",", "."))
        p.price_cents = int(round(price_eur * 100))
        p.is_active = "is_active" in request.form

        # image
        file = request.files.get("image")
        if file and file.filename:
            if not _allowed(file.filename):
                flash("Format d'image non autorisé", "danger")
            else:
                filename = secure_filename(file.filename)
                save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
                file.save(save_path)
                p.image_filename = filename

        # Allergènes (liste d'ids)
        selected = [int(x) for x in request.form.getlist("allergens")]
        p.allergens = Allergen.query.filter(Allergen.id.in_(selected)).all()

        db.session.add(p)
        db.session.commit()
        return redirect(url_for("admin.products_list"))

    return render_template("admin/product_form.html", p=p, categories=categories, allergens=allergens)

# ---------- Allergens ----------
@bp.get("/allergens")
def allergens_list():
    rows = Allergen.query.order_by(Allergen.label).all()
    return render_template("admin/allergens_list.html", rows=rows)

@bp.route("/allergens/new", methods=["GET", "POST"])
@bp.route("/allergens/<int:id>/edit", methods=["GET", "POST"])
def allergen_form(id=None):
    a = Allergen.query.get(id) if id else Allergen()
    if request.method == "POST":
        a.code = request.form["code"].upper().strip()
        a.label = request.form["label"].strip()
        a.icon  = request.form.get("icon")
        db.session.add(a)
        db.session.commit()
        return redirect(url_for("admin.allergens_list"))
    return render_template("admin/allergen_form.html", a=a)

# ---------- Tables (QR) ----------
@bp.get("/tables")
def tables_list():
    rows = DiningTable.query.order_by(DiningTable.id).all()
    return render_template("admin/tables_list.html", rows=rows)

@bp.post("/tables/new")
def tables_new():
    name = request.form["name"].strip()
    t = DiningTable(name=name)  # qr_token auto
    db.session.add(t)
    db.session.commit()
    return redirect(url_for("admin.tables_list"))

@bp.get("/tables/<int:id>/qr")
def table_qr(id):
    t = DiningTable.query.get_or_404(id)
    # URL du QR : /order/t/<token>
    data = request.url_root.rstrip("/") + "/order/t/" + t.qr_token
    img = qrcode.make(data)
    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png", as_attachment=True, download_name=f"table_{t.id}.png")
