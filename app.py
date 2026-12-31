import os

from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, flash, session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from mysql.connector import IntegrityError
from dotenv import load_dotenv

from api_service import fetch_prices
from db import get_db_connection


# LOAD ENVIRONMENT SETTINGS
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# DEMONSTRATION DATA
products = [
    {
        "id": 1,
        "name": "Amul Taaza Milk",
        "brand": "Amul",
        "category": "Dairy",
        "quantity": "1 L",
        "prices": {"Blinkit": 68, "Zepto": 72, "BigBasket": 70}
    },
    {
        "id": 2,
        "name": "Amul Butter",
        "brand": "Amul",
        "category": "Dairy",
        "quantity": "100 g",
        "prices": {"Blinkit": 58, "Zepto": 60, "BigBasket": 55}
    },
    {
        "id": 3,
        "name": "Potato",
        "brand": "Fresh Produce",
        "category": "Vegetables",
        "quantity": "1 kg",
        "prices": {"Blinkit": 35, "Zepto": 38, "BigBasket": 32}
    },
    {
        "id": 4,
        "name": "Tomato",
        "brand": "Fresh Produce",
        "category": "Vegetables",
        "quantity": "1 kg",
        "prices": {"Blinkit": 40, "Zepto": 42, "BigBasket": 38}
    },
    {
        "id": 5,
        "name": "Apple",
        "brand": "Fresh Produce",
        "category": "Fruits",
        "quantity": "1 kg",
        "prices": {"Blinkit": 150, "Zepto": 145, "BigBasket": 155}
    },
    {
        "id": 6,
        "name": "White Bread",
        "brand": "Bakery",
        "category": "Bakery",
        "quantity": "400 g",
        "prices": {"Blinkit": 40, "Zepto": 42, "BigBasket": 38}
    },
    {
        "id": 7,
        "name": "Sugar",
        "brand": "Daily Essentials",
        "category": "Groceries",
        "quantity": "1 kg",
        "prices": {"Blinkit": 48, "Zepto": 50, "BigBasket": 46}
    },
    {
        "id": 8,
        "name": "India Gate Rice",
        "brand": "India Gate",
        "category": "Groceries",
        "quantity": "1 kg",
        "prices": {"Blinkit": 120, "Zepto": 125, "BigBasket": 115}
    }
]


def prepare_product(product):
    available_prices = {
        store: price
        for store, price in product["prices"].items()
        if price is not None
    }

    if available_prices:
        cheapest_store = min(
            available_prices,
            key=available_prices.get
        )
        product["lowest_price"] = available_prices[cheapest_store]
        product["cheapest_store"] = cheapest_store
    else:
        product["lowest_price"] = None
        product["cheapest_store"] = None

    return product


# HOME PAGE
@app.route("/")
def home():
    featured_products = [
        prepare_product(product.copy())
        for product in products[:4]
    ]

    return render_template(
        "index.html",
        featured_products=featured_products
    )


# USER REGISTRATION
# Database columns used here match the login/admin routes below:
# user_id, name, email, password_hash, role, created_at
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password or not confirm_password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("register"))

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute(
                "SELECT user_id FROM users WHERE email = %s",
                (email,)
            )

            if cursor.fetchone():
                flash("This email is already registered. Please log in.", "error")
                return redirect(url_for("login"))

            password_hash = generate_password_hash(password)

            cursor.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
                """,
                (name, email, password_hash, "customer")
            )

            connection.commit()
            flash("Account created successfully! Please log in.", "success")
            return redirect(url_for("login"))

        except IntegrityError:
            if connection:
                connection.rollback()
            flash("This email is already registered. Please log in.", "error")
            return redirect(url_for("login"))

        except Exception:
            if connection:
                connection.rollback()
            app.logger.exception("Registration failed")
            flash("Registration failed. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    return render_template("register.html")


# USER LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT user_id, name, email, password_hash, role
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(user["password_hash"], password):
                # Record successful login in login_history.
                cursor.execute(
                    """
                    INSERT INTO login_history (user_id)
                    VALUES (%s)
                    """,
                    (user["user_id"],)
                )
                connection.commit()

                session.clear()
                session["user_id"] = user["user_id"]
                session["name"] = user["name"]
                session["email"] = user["email"]
                session["role"] = user["role"]

                flash("Welcome back, " + user["name"] + "!", "success")
                return redirect(url_for("home"))

            flash("Invalid email or password.", "error")
            return redirect(url_for("login"))

        except Exception:
            if connection:
                connection.rollback()
            app.logger.exception("Login failed")
            flash("Unable to log in. Please try again.", "error")
            return redirect(url_for("login"))

        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    return render_template("login.html")


# USER LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


# ADMIN DASHBOARD
@app.route("/admin")
def admin_dashboard():
    if "user_id" not in session:
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    if session.get("role") != "admin":
        flash("You are not authorised to access this page.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM users")
        total_users = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM login_history")
        total_logins = cursor.fetchone()["total"]

        cursor.execute(
            "SELECT COUNT(DISTINCT user_id) AS total FROM login_history"
        )
        unique_logged_in_users = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM login_history
            WHERE DATE(login_at) = CURDATE()
            """
        )
        today_logins = cursor.fetchone()["total"]

        cursor.execute(
            """
            SELECT user_id, name, email, created_at, role
            FROM users
            ORDER BY created_at DESC
            """
        )
        registered_users = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                lh.login_id,
                u.name,
                u.email,
                lh.login_at
            FROM login_history AS lh
            JOIN users AS u ON lh.user_id = u.user_id
            ORDER BY lh.login_at DESC
            LIMIT 100
            """
        )
        recent_logins = cursor.fetchall()

        return render_template(
            "admin.html",
            total_users=total_users,
            total_logins=total_logins,
            unique_logged_in_users=unique_logged_in_users,
            today_logins=today_logins,
            registered_users=registered_users,
            recent_logins=recent_logins
        )

    except Exception:
        app.logger.exception("Admin dashboard failed")
        flash("Could not load the admin dashboard.", "error")
        return redirect(url_for("home"))

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# LIVE PRODUCT SEARCH
@app.route("/search")
def search():
    query = (
        request.args.get("product", "").strip()
        or request.args.get("category", "").strip()
    )

    if not query:
        return render_template(
            "results.html",
            products=[],
            heading="Search Results",
            query="",
            cheapest=None,
            pincode="700099",
            error=None
        )

    try:
        data = fetch_prices(query)

        return render_template(
            "results.html",
            products=data["results"],
            heading="Live Price Comparison",
            query=query,
            cheapest=data["cheapest"],
            pincode=data["pincode"],
            error=None
        )

    except Exception as error:
        app.logger.exception("Product search failed")

        return render_template(
            "results.html",
            products=[],
            heading="Price Search",
            query=query,
            cheapest=None,
            pincode="700099",
            error=str(error)
        )


# PRODUCT COMPARISON API
@app.route("/api/compare")
def compare_api():
    product = request.args.get("product", "").strip()

    if not product:
        return jsonify({
            "error": "Please enter a product name."
        }), 400

    try:
        result = fetch_prices(product)
        return jsonify(result)

    except Exception as error:
        app.logger.exception("API comparison failed")
        return jsonify({"error": str(error)}), 502


if __name__ == "__main__":
    app.run(debug=True)
