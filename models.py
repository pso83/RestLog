from datetime import datetime
from uuid import uuid4
from extensions import db

# Association Produit <-> Allergène
product_allergen = db.Table(
    "product_allergen",
    db.Column("product_id", db.Integer, db.ForeignKey("product.id"), primary_key=True),
    db.Column("allergen_id", db.Integer, db.ForeignKey("allergen.id"), primary_key=True),
)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    position = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    products = db.relationship("Product", backref="category", lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    price_cents = db.Column(db.Integer, nullable=False, default=0)  # prix en centimes
    image_filename = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=False)

    allergens = db.relationship("Allergen", secondary=product_allergen, lazy="subquery",
                                backref=db.backref("products", lazy=True))

    @property
    def price_eur(self):
        return self.price_cents / 100.0

class Allergen(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)  # ex: GLUTEN, LAIT, OEUF, ARACHIDES
    label = db.Column(db.String(120), nullable=False)
    icon = db.Column(db.String(120))  # nom d'icône optionnel (ex: bootstrap icon)

class DiningTable(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)   # "Table 12"
    qr_token = db.Column(db.String(64), unique=True, nullable=False, default=lambda: uuid4().hex)

    orders = db.relationship("Order", backref="table", lazy=True)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    table_id = db.Column(db.Integer, db.ForeignKey("dining_table.id"), nullable=False)
    party_size = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="pending")  # pending, submitted, paid, canceled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship("OrderItem", backref="order", lazy=True, cascade="all, delete-orphan")

    @property
    def total_cents(self):
        return sum(i.total_cents for i in self.items)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    qty = db.Column(db.Integer, nullable=False, default=1)
    unit_cents = db.Column(db.Integer, nullable=False, default=0)

    product = db.relationship("Product")

    @property
    def total_cents(self):
        return self.qty * self.unit_cents
