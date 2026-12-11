from decimal import Decimal
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.extensions import db
from app.routes import client_required
from app.models.product import Product

products_bp = Blueprint("products", __name__, url_prefix="/client/products")


@products_bp.route("")
@client_required
def list_products():
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    filter_stock = request.args.get("stock", "").strip()  # "low" or ""

    query = Product.query.filter_by(business_id=current_user.id)

    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            db.or_(
                Product.name.ilike(search_fmt),
                Product.sku.ilike(search_fmt),
                Product.category.ilike(search_fmt)
            )
        )

    if category:
        query = query.filter_by(category=category)

    products = query.order_by(Product.name.asc()).all()

    if filter_stock == "low":
        products = [p for p in products if p.is_low_stock]

    # Unique categories for filter dropdown
    categories = db.session.query(Product.category).filter_by(business_id=current_user.id).distinct().all()
    categories = [c[0] for c in categories if c[0]]

    low_stock_count = sum(1 for p in Product.query.filter_by(business_id=current_user.id).all() if p.is_low_stock)

    return render_template(
        "client/products.html",
        products=products,
        categories=categories,
        search=search,
        selected_category=category,
        filter_stock=filter_stock,
        low_stock_count=low_stock_count
    )


@products_bp.route("/new", methods=["POST"])
@client_required
def create_product():
    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip().upper()
    category = request.form.get("category", "General").strip()
    price_str = request.form.get("price", "0.00").strip()
    stock_qty_str = request.form.get("stock_quantity", "0").strip()
    low_stock_str = request.form.get("low_stock_threshold", "5").strip()
    description = request.form.get("description", "").strip()

    if not name or not sku:
        flash("Product name and SKU are required.", "danger")
        return redirect(url_for("products.list_products"))

    # Check for SKU duplicate within the business
    existing_sku = Product.query.filter_by(business_id=current_user.id, sku=sku).first()
    if existing_sku:
        flash(f"A product with SKU '{sku}' already exists in your inventory.", "danger")
        return redirect(url_for("products.list_products"))

    try:
        price = Decimal(price_str)
        stock_quantity = int(stock_qty_str)
        low_stock_threshold = int(low_stock_str)
    except Exception:
        flash("Invalid price or stock quantity.", "danger")
        return redirect(url_for("products.list_products"))

    product = Product(
        business_id=current_user.id,
        name=name,
        sku=sku,
        category=category or "General",
        price=price,
        stock_quantity=stock_quantity,
        low_stock_threshold=low_stock_threshold,
        description=description if description else None
    )
    db.session.add(product)
    db.session.commit()

    flash(f"Product '{product.name}' added to inventory.", "success")
    return redirect(url_for("products.list_products"))


@products_bp.route("/<int:id>/edit", methods=["POST"])
@client_required
def edit_product(id):
    product = Product.query.filter_by(id=id, business_id=current_user.id).first_or_404()

    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip().upper()
    category = request.form.get("category", "General").strip()
    price_str = request.form.get("price", "0.00").strip()
    stock_qty_str = request.form.get("stock_quantity", "0").strip()
    low_stock_str = request.form.get("low_stock_threshold", "5").strip()
    description = request.form.get("description", "").strip()

    if not name or not sku:
        flash("Product name and SKU are required.", "danger")
        return redirect(url_for("products.list_products"))

    existing_sku = Product.query.filter(
        Product.business_id == current_user.id,
        Product.sku == sku,
        Product.id != product.id
    ).first()
    if existing_sku:
        flash(f"Another product with SKU '{sku}' already exists.", "danger")
        return redirect(url_for("products.list_products"))

    try:
        product.price = Decimal(price_str)
        product.stock_quantity = int(stock_qty_str)
        product.low_stock_threshold = int(low_stock_str)
    except Exception:
        flash("Invalid numerical values for price or stock.", "danger")
        return redirect(url_for("products.list_products"))

    product.name = name
    product.sku = sku
    product.category = category or "General"
    product.description = description if description else None

    db.session.commit()
    flash(f"Product '{product.name}' updated.", "success")
    return redirect(url_for("products.list_products"))


@products_bp.route("/<int:id>/delete", methods=["POST"])
@client_required
def delete_product(id):
    product = Product.query.filter_by(id=id, business_id=current_user.id).first_or_404()
    p_name = product.name
    db.session.delete(product)
    db.session.commit()
    flash(f"Product '{p_name}' deleted.", "success")
    return redirect(url_for("products.list_products"))
