import os
from flask import Blueprint, render_template
from models import Category, Product
from extensions import db

bp = Blueprint("public", __name__)

@bp.route("/")
def home():
    # Mode "kiosque" : menu tactile plein écran
    categories = Category.query.filter_by(is_active=True).order_by(Category.position, Category.name).all()
    # produits préchargés
    products_by_cat = {
        c.id: Product.query.filter_by(category_id=c.id, is_active=True).order_by(Product.name).all()
        for c in categories
    }
    return render_template("public/menu.html", categories=categories, products_by_cat=products_by_cat)
