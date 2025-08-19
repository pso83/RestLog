from flask import Blueprint, render_template, request, redirect, url_for, session, abort
from models import DiningTable, Category, Product, Order, OrderItem
from extensions import db

bp = Blueprint("order", __name__)

def _get_cart():
    return session.setdefault("cart", [])  # [{product_id, name, unit_cents, qty}]

@bp.route("/t/<token>")
def enter_with_token(token):
    table = DiningTable.query.filter_by(qr_token=token).first()
    if not table:
        abort(404)
    session["table_id"] = table.id
    session.pop("cart", None)
    session.pop("party_size", None)
    return redirect(url_for("order.start"))

@bp.route("/start", methods=["GET", "POST"])
def start():
    if request.method == "POST":
        party_size = max(1, int(request.form.get("party_size", 1)))
        session["party_size"] = party_size
        return redirect(url_for("order.menu"))
    return render_template("public/order_start.html")

@bp.route("/menu")
def menu():
    if "table_id" not in session:
        return redirect(url_for("order.start"))
    categories = Category.query.filter_by(is_active=True).order_by(Category.position, Category.name).all()
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    return render_template("public/order_menu.html",
                           categories=categories, products=products, cart=_get_cart())

@bp.post("/cart/add")
def cart_add():
    product_id = int(request.form["product_id"])
    qty = max(1, int(request.form.get("qty", 1)))
    product = Product.query.get_or_404(product_id)

    cart = _get_cart()
    # merge
    for item in cart:
        if item["product_id"] == product_id:
            item["qty"] += qty
            break
    else:
        cart.append({
            "product_id": product.id,
            "name": product.name,
            "unit_cents": product.price_cents,
            "qty": qty,
        })
    session.modified = True
    return redirect(url_for("order.menu"))

@bp.get("/cart")
def cart_view():
    return render_template("public/cart.html", cart=_get_cart())

@bp.post("/cart/update")
def cart_update():
    cart = _get_cart()
    new_qtys = request.form.getlist("qty")
    for i, qty_str in enumerate(new_qtys):
        cart[i]["qty"] = max(0, int(qty_str or 0))
    # remove zeros
    session["cart"] = [it for it in cart if it["qty"] > 0]
    session.modified = True
    return redirect(url_for("order.cart_view"))

@bp.post("/submit")
def submit():
    if "table_id" not in session or "party_size" not in session:
        return redirect(url_for("order.start"))

    table_id = session["table_id"]
    party_size = session["party_size"]
    cart = _get_cart()
    if not cart:
        return redirect(url_for("order.menu"))

    order = Order(table_id=table_id, party_size=party_size, status="submitted")
    db.session.add(order)
    db.session.flush()

    for it in cart:
        db.session.add(OrderItem(
            order_id=order.id,
            product_id=it["product_id"],
            qty=it["qty"],
            unit_cents=it["unit_cents"]
        ))
    db.session.commit()

    # reset panier
    session.pop("cart", None)
    return render_template("public/cart.html", cart=[], success=True, order_id=order.id)
