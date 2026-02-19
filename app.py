from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import time
from sqlalchemy import or_


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///farmcart.db'
app.config['SECRET_KEY'] = 'your_secret_key'
db = SQLAlchemy(app)

# Define upload folder
UPLOAD_FOLDER = 'static/uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# Define models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    
    # Relationships
    products = db.relationship('Product', backref='farmer', lazy=True)
    orders = db.relationship('Order', backref='customer', lazy=True)
    feedbacks = db.relationship('Feedback', backref='user', lazy=True)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))
    grade = db.Column(db.String(10))
    price_per_unit = db.Column(db.Float, nullable=False)
    quantity_available = db.Column(db.Integer)
    description = db.Column(db.Text)
    photo_path = db.Column(db.String(200))
    location = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    order_date = db.Column(db.DateTime, default=db.func.current_timestamp())
    status = db.Column(db.String(20), default='placed')
    total_amount = db.Column(db.Float)
    delivery_address = db.Column(db.Text)
    payment_method = db.Column(db.String(20))
    delivery_method = db.Column(db.String(20))
    order_items = db.relationship('OrderItem', backref='order', lazy=True)
    # created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    # order_items = db.relationship('OrderItem', backref='order', lazy=True)

# class OrderItem(db.Model):
    # id = db.Column(db.Integer, primary_key=True)
    # order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    # product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    # quantity = db.Column(db.Integer, nullable=False)
    # price = db.Column(db.Float, nullable=False)
    # product = db.relationship('Product', backref='order_items')

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)
    product = db.relationship('Product', backref='order_items')


# class Product(db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100), nullable=False)
#     # other fields
#     order_items = db.relationship('OrderItem', backref='product')


class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())


# Create tables
with app.app_context():
    db.create_all()


# ============ ROUTES ============

@app.route('/')
def home():
    return render_template('home.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form.get('confirm_password')
        role = request.form['role']
        phone = request.form.get('phone')
        
        if password != confirm_password:
            error = 'Passwords do not match!'
        elif User.query.filter_by(email=email).first():
            error = 'Email already registered! Please use a different email.'
        elif role == 'admin' and User.query.filter_by(role='admin').first():
            error = 'Admin account already exists! Only one admin is allowed.'
        elif not role:
            error = 'Please select a role!'
        else:
            hashed_password = generate_password_hash(password)
            new_user = User(name=name, email=email, password=hashed_password, role=role, phone=phone)
            try:
                db.session.add(new_user)
                db.session.commit()
                return redirect(url_for('login'))
            except Exception as e:
                db.session.rollback()
                error = f'Registration failed: {str(e)}'
    
    return render_template('register.html', error=error)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            session['user'] = {'id': user.id, 'name': user.name, 'email': user.email, 'role': user.role}
            if user.role == 'farmer':
                return redirect(url_for('farmer_dashboard'))
            elif user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('home'))
        return 'Invalid credentials'
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.route('/products')
def products():
    products = Product.query.all()
    return render_template('products.html', products=products)




@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template('product_detail.html', product=product)


# @app.route('/order/<int:product_id>', methods=['GET', 'POST'])
# def order_page(product_id):
#     product = Product.query.get_or_404(product_id)
#     if request.method == 'POST':
#         customer_id = session['user']['id'] if 'user' in session else None
#         if not customer_id:
#             return redirect(url_for('login'))
        
#         full_name = request.form['full_name']
#         phone = request.form['phone']
#         address = request.form['address']
#         city = request.form['city']
#         zip_code = request.form['zip']
#         delivery_method = request.form['delivery_method']
#         payment_method = request.form['payment_method']
#         quantity = int(request.form['quantity'])
        
#         total_amount = product.price_per_unit * quantity + 50  # 50 is delivery charge
        
#         delivery_address = f"{address}, {city}, {zip_code}"
        
#         new_order = Order(
#             customer_id=customer_id,
#             status='placed',
#             total_amount=total_amount,
#             delivery_address=delivery_address,
#             payment_method=payment_method,
#             delivery_method=delivery_method
#         )
        
#         db.session.add(new_order)
#         db.session.commit()
        
#         return redirect(url_for('home'))
    
#     return render_template('order.html', product=product)

@app.route('/order/<int:product_id>', methods=['GET', 'POST'])
def order_page(product_id):
    product = Product.query.get_or_404(product_id)

    if request.method == 'POST':
        if 'user' not in session:
            return redirect(url_for('login'))

        customer_id = session['user']['id']
        address = request.form['address']
        city = request.form['city']
        zip_code = request.form['zip']
        delivery_method = request.form['delivery_method']
        payment_method = request.form['payment_method']
        quantity = int(request.form['quantity'])

        total_amount = product.price_per_unit * quantity + 50
        delivery_address = f"{address}, {city}, {zip_code}"

        new_order = Order(
            customer_id=customer_id,
            status='placed',
            total_amount=total_amount,
            delivery_address=delivery_address,
            payment_method=payment_method,
            delivery_method=delivery_method
        )
        db.session.add(new_order)
        db.session.commit()
        order_item = OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=quantity,
            price=product.price_per_unit
        )
        db.session.add(order_item)

        # reduce available quantity for direct order
        product.quantity_available = (product.quantity_available or 0) - quantity

        db.session.commit()


        return redirect(url_for('order_confirmation', order_id=new_order.id))

    return render_template('order.html', product=product)

@app.route('/add-product', methods=['POST'])
def add_product():
    if 'user' not in session or session['user']['role'] != 'farmer':
        return redirect(url_for('login'))
    
    try:
        farmer_id = session['user']['id']
        name = request.form.get('name')
        category = request.form.get('category')
        grade = request.form.get('grade')
        price_per_unit = float(request.form.get('price_per_unit', 0))
        quantity_available = int(request.form.get('quantity_available', 0))
        location = request.form.get('location')
        description = request.form.get('description', '')
        
        # Validate required fields
        if not all([name, category, grade, price_per_unit, quantity_available, location]):
            return "Error: All fields are required!", 400
        
        # Handle file upload
        photo_path = None
        if 'photo' in request.files:
            file = request.files['photo']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                filename = f"{int(time.time())}_{filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                photo_path = f'/static/uploads/{filename}'
        
        # Create new product
        new_product = Product(
            farmer_id=farmer_id,
            name=name,
            category=category,
            grade=grade,
            price_per_unit=price_per_unit,
            quantity_available=quantity_available,
            location=location,
            description=description,
            photo_path=photo_path
        )
        
        db.session.add(new_product)
        db.session.commit()
        
        return redirect(url_for('farmer_dashboard'))
    
    except Exception as e:
        print(f"Error adding product: {str(e)}")
        return f"Error: {str(e)}", 500


@app.route('/farmer/dashboard')
def farmer_dashboard():
    if 'user' not in session or session['user']['role'] != 'farmer':
        return redirect(url_for('login'))
    
    farmer_id = session['user']['id']

    # Farmer's products
    products = Product.query.filter_by(farmer_id=farmer_id).all()

    # For now: show ALL orders in the system so the count is never 0 if any order exists
    orders = Order.query.all()

    total_revenue = sum((o.total_amount or 0) for o in orders) if orders else 0
    pending_orders = len([o for o in orders if o.status == 'placed']) if orders else 0

    return render_template(
        'farmer_dashboard.html',
        products=products,
        orders=orders,
        total_revenue=total_revenue,
        pending_orders=pending_orders
    )

@app.route('/farmer/edit-product/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    product = Product.query.get(product_id)
    if not product:
        return redirect(url_for('farmer_dashboard'))

    if request.method == 'POST':
        product.name = request.form.get('name')
        product.category = request.form.get('category')
        product.grade = request.form.get('grade')
        product.price_per_unit = request.form.get('price_per_unit')
        product.quantity_available = request.form.get('quantity_available')
        product.location = request.form.get('location')
        product.description = request.form.get('description')
        db.session.commit()
        return redirect(url_for('farmer_dashboard'))

    return render_template('edit_product.html', product=product)


@app.route('/farmer/order-details/<int:order_id>', endpoint='farmer_order_details')
def farmer_order_details(order_id):
    order = Order.query.get(order_id)
    if order:
        return render_template('farmer_order_details.html', order=order)
    return redirect(url_for('farmer_dashboard'))

@app.route('/farmer/delete-product/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    product = Product.query.get(product_id)
    if product and product.farmer_id == session['user']['id']:
        # Delete related order items
        OrderItem.query.filter_by(product_id=product_id).delete()
        # Delete the product
        db.session.delete(product)
        db.session.commit()
    return redirect(url_for('farmer_dashboard'))




@app.route('/admin/dashboard')
def admin_dashboard():
    if 'user' not in session or session['user']['role'] != 'admin':
        return redirect(url_for('login'))

    # Filter users
    search = request.args.get('search', '').strip()
    role = request.args.get('role', '').strip()

    users_query = User.query
    if search:
        users_query = users_query.filter(
            or_(
                User.name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%')
            )
        )
    if role:
        users_query = users_query.filter_by(role=role)
    users = users_query.all()

    # Filter products
    product_search = request.args.get('product_search', '').strip()
    category = request.args.get('category', '').strip()

    products_query = Product.query
    if product_search:
        products_query = products_query.filter(Product.name.ilike(f'%{product_search}%'))
    if category:
        products_query = products_query.filter_by(category=category)
    products = products_query.all()

    # Filter orders
    order_status = request.args.get('status', '').strip()

    orders_query = Order.query
    if order_status:
        orders_query = orders_query.filter_by(status=order_status)
    orders = orders_query.all()

    feedbacks = Feedback.query.all()
    total_revenue = sum((o.total_amount or 0) for o in orders) if orders else 0

    return render_template(
        'admin_dashboard.html',
        users=users,
        products=products,
        orders=orders,
        feedbacks=feedbacks,
        total_revenue=total_revenue
    )

    
@app.route('/admin/delete-user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    user = User.query.get(user_id)
    if user:
        # Delete user's products
        Product.query.filter_by(farmer_id=user_id).delete()
        # Delete user's orders
        Order.query.filter_by(customer_id=user_id).delete()
        # Delete user
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete-all-orders', methods=['POST'])
def delete_all_orders():
    if 'user' not in session or session['user']['role'] != 'admin':
        return redirect(url_for('login'))

    # Delete all order items first
    OrderItem.query.delete()
    # Delete all orders
    Order.query.delete()
    db.session.commit()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/view-user/<int:user_id>')
def view_user(user_id):
    user = User.query.get(user_id)
    if user:
        return render_template('view_user.html', user=user)
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/view-product/<int:product_id>')
def view_product(product_id):
    product = Product.query.get(product_id)
    if product:
        return render_template('view_product.html', product=product)
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/view-order/<int:order_id>')
def view_order(order_id):
    order = Order.query.get(order_id)
    if order:
        return render_template('view_order.html', order=order)
    return redirect(url_for('admin_dashboard'))


@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        
        new_feedback = Feedback(
            user_id=session['user']['id'] if 'user' in session else None,
            name=name,
            email=email,
            message=message
        )
        db.session.add(new_feedback)
        db.session.commit()
        return redirect(url_for('home'))
    
    return render_template('feedback.html')


@app.route('/search', methods=['GET'])
def search_products():
    search_query = request.args.get('q', '').lower()
    grade = request.args.get('grade', '').lower()
    category = request.args.get('category', '').lower()
    
    all_products = Product.query.all()
    
    # Filter by search query
    if search_query:
        all_products = [p for p in all_products if search_query in p.name.lower()]
    
    # Filter by grade
    if grade:
        all_products = [p for p in all_products if p.grade.lower() == grade]
    
    # Filter by category
    if category:
        all_products = [p for p in all_products if p.category.lower() == category]
    
    return render_template('products.html', products=all_products)


@app.route('/cart')
def view_cart():
    cart = session.get('cart', [])
    cart_items = []
    total_price = 0

    for item in cart:
        product = Product.query.get(item['product_id'])
        if product:
            item_total = product.price_per_unit * item['quantity']
            total_price += item_total
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'item_total': item_total
            })

    return render_template('cart.html', cart_items=cart_items, total_price=total_price)

@app.route('/add-to-cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    quantity = int(request.form.get('quantity', 1))

    if 'cart' not in session:
        session['cart'] = []

    for item in session['cart']:
        if item['product_id'] == product_id:
            item['quantity'] += quantity
            session.modified = True
            return redirect(url_for('view_cart'))

    session['cart'].append({'product_id': product_id, 'quantity': quantity})
    session.modified = True
    return redirect(url_for('view_cart'))




@app.route('/remove-from-cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'cart' in session:
        session['cart'] = [item for item in session['cart'] if item['product_id'] != product_id]
        session.modified = True
    
    return redirect(url_for('view_cart'))


@app.route('/update-cart/<int:product_id>/<int:quantity>')
def update_cart(product_id, quantity):
    if quantity <= 0:
        return remove_from_cart(product_id)
    
    if 'cart' in session:
        for item in session['cart']:
            if item['product_id'] == product_id:
                item['quantity'] = quantity
                session.modified = True
                break
    
    return redirect(url_for('view_cart'))


@app.route('/clear-cart')
def clear_cart():
    session['cart'] = []
    session.modified = True
    return redirect(url_for('view_cart'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user' not in session:
        return redirect(url_for('login'))

    cart = session.get('cart', [])
    if not cart:
        return redirect(url_for('view_cart'))

    if request.method == 'POST':
        # Calculate total
        total_amount = 0
        for item in cart:
            product = Product.query.get(item['product_id'])
            if product:
                total_amount += product.price_per_unit * item['quantity']

        total_amount += 50  # Delivery charge

        delivery_address = f"{request.form['address']}, {request.form['city']}, {request.form['zip']}"

        # Create order
        new_order = Order(
            customer_id=session['user']['id'],
            status='placed',
            total_amount=total_amount,
            delivery_address=delivery_address,
            payment_method=request.form['payment_method'],
            delivery_method=request.form['delivery_method']
        )

        db.session.add(new_order)
        db.session.commit()

        # Create order items
                # Create order items and reduce stock
        for item in cart:
            product = Product.query.get(item['product_id'])
            if product:
                order_item = OrderItem(
                    order_id=new_order.id,
                    product_id=product.id,
                    quantity=item['quantity'],
                    price=product.price_per_unit
                )
                db.session.add(order_item)

                # reduce available quantity
                product.quantity_available = (product.quantity_available or 0) - item['quantity']

        db.session.commit()


        # Clear cart
        session['cart'] = []
        session.modified = True

        return redirect(url_for('order_confirmation', order_id=new_order.id))

    # Calculate cart totals
    cart_items = []
    subtotal = 0

    for item in cart:
        product = Product.query.get(item['product_id'])
        if product:
            item_total = product.price_per_unit * item['quantity']
            subtotal += item_total
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'item_total': item_total
            })

    delivery_charge = 50
    total = subtotal + delivery_charge

    return render_template('checkout.html',
                           cart_items=cart_items,
                           subtotal=subtotal,
                           delivery_charge=delivery_charge,
                           total=total)



@app.route('/order-confirmation/<int:order_id>')
def order_confirmation(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template('order_confirmation.html', order=order)

@app.route('/track-order/<int:order_id>')
def track_order(order_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    order = Order.query.get_or_404(order_id)

    # only allow the customer who placed it to see
    if order.customer_id != session['user']['id']:
        return redirect(url_for('home'))

    return render_template('track_order.html', order=order)


   
@app.route('/debug-last-order')
def debug_last_order():
    last = Order.query.order_by(Order.id.desc()).first()
    if not last:
        return "NO ORDERS"

    lines = []
    lines.append(f"Order ID: {last.id}")
    lines.append(f"Customer ID: {last.customer_id}")
    lines.append(f"Total: {last.total_amount}")
    lines.append(f"Items count: {len(last.order_items)}")

    for it in last.order_items:
        lines.append(
            f"  item_id={it.id}, product_id={it.product_id}, qty={it.quantity}, price={it.price}"
        )

    return "<br>".join(lines)


if __name__ == '__main__':
    app.run(debug=True)