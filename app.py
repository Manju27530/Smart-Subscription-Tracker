from flask import Flask, render_template, request, redirect, session, jsonify
from database import get_connection
from datetime import date

app = Flask(__name__)
app.secret_key = "smart-subscription-secret-key"


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():
    return redirect("/login")


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        try:
            connection = get_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT *
                FROM users
                WHERE email = %s
                AND password = %s
            """, (email, password))

            user = cursor.fetchone()

            cursor.close()
            connection.close()

            if user:
                session["user_id"] = user["user_id"]
                session["name"] = user["name"]

                return redirect("/dashboard")

            return "Invalid Email or Password"

        except Exception as e:
            return "Login Failed: " + str(e)

    return render_template("login.html")


# =========================================================
# REGISTER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO users
                (name, email, password)
                VALUES (%s, %s, %s)
            """, (name, email, password))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect("/login")

        except Exception as e:
            return "Registration Failed: " + str(e)

    return render_template("register.html")


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    try:

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # -------------------------------------------------
        # ACTIVE COUNT
        # -------------------------------------------------

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM subscriptions
            WHERE user_id = %s
            AND status = 'Active'
        """, (user_id,))

        active_count = cursor.fetchone()["total"]

        # -------------------------------------------------
        # MONTHLY SPENDING
        # -------------------------------------------------

        cursor.execute("""
            SELECT COALESCE(
                SUM(
                    CASE
                        WHEN billing_cycle = 'Monthly'
                            THEN amount
                        WHEN billing_cycle = 'Yearly'
                            THEN amount / 12
                        ELSE 0
                    END
                ), 0
            ) AS total

            FROM subscriptions

            WHERE user_id = %s
            AND status = 'Active'
        """, (user_id,))

        monthly_spending = float(
            cursor.fetchone()["total"] or 0
        )

        # -------------------------------------------------
        # YEARLY SPENDING
        # -------------------------------------------------

        cursor.execute("""
            SELECT COALESCE(
                SUM(
                    CASE
                        WHEN billing_cycle = 'Monthly'
                            THEN amount * 12
                        WHEN billing_cycle = 'Yearly'
                            THEN amount
                        ELSE 0
                    END
                ), 0
            ) AS total

            FROM subscriptions

            WHERE user_id = %s
            AND status = 'Active'
        """, (user_id,))

        yearly_spending = float(
            cursor.fetchone()["total"] or 0
        )

        # -------------------------------------------------
        # ALL SUBSCRIPTIONS
        # -------------------------------------------------

        cursor.execute("""
            SELECT *
            FROM subscriptions
            WHERE user_id = %s
            ORDER BY renewal_date ASC
        """, (user_id,))

        subscriptions = cursor.fetchall()

        # -------------------------------------------------
        # CATEGORY DATA
        # -------------------------------------------------

        cursor.execute("""
            SELECT
                category,
                SUM(
                    CASE
                        WHEN billing_cycle = 'Monthly'
                            THEN amount
                        WHEN billing_cycle = 'Yearly'
                            THEN amount / 12
                        ELSE 0
                    END
                ) AS total

            FROM subscriptions

            WHERE user_id = %s
            AND status = 'Active'

            GROUP BY category
            ORDER BY total DESC
        """, (user_id,))

        category_rows = cursor.fetchall()

        category_labels = []
        category_values = []

        for row in category_rows:

            category_labels.append(
                row["category"]
            )

            category_values.append(
                round(float(row["total"] or 0), 2)
            )

        # -------------------------------------------------
        # MOST EXPENSIVE SUBSCRIPTION
        # -------------------------------------------------

        cursor.execute("""
            SELECT *
            FROM subscriptions
            WHERE user_id = %s
            AND status = 'Active'
            ORDER BY
                CASE
                    WHEN billing_cycle = 'Monthly'
                        THEN amount
                    ELSE amount / 12
                END DESC
            LIMIT 1
        """, (user_id,))

        expensive_subscription = cursor.fetchone()

        # -------------------------------------------------
        # SMART ANALYSIS
        # -------------------------------------------------

        today = date.today()

        potential_monthly_savings = 0
        upcoming_count = 0
        low_usage_count = 0

        for subscription in subscriptions:

            # ---------------------------------------------
            # RENEWAL
            # ---------------------------------------------

            renewal_date = subscription["renewal_date"]

            if renewal_date:

                days_left = (
                    renewal_date - today
                ).days

                subscription["days_left"] = days_left

                if days_left < 0:

                    subscription["reminder"] = (
                        "Renewal overdue"
                    )

                    subscription["reminder_class"] = "danger"

                elif days_left == 0:

                    subscription["reminder"] = (
                        "Renewal today"
                    )

                    subscription["reminder_class"] = "danger"

                    upcoming_count += 1

                elif days_left <= 7:

                    subscription["reminder"] = (
                        f"Renewal in {days_left} days"
                    )

                    subscription["reminder_class"] = "danger"

                    upcoming_count += 1

                elif days_left <= 15:

                    subscription["reminder"] = (
                        f"Renewal in {days_left} days"
                    )

                    subscription["reminder_class"] = "warning"

                    upcoming_count += 1

                else:

                    subscription["reminder"] = (
                        f"Renewal in {days_left} days"
                    )

                    subscription["reminder_class"] = "success"

            else:

                subscription["reminder"] = "No renewal date"
                subscription["reminder_class"] = "neutral"

            # ---------------------------------------------
            # USAGE
            # ---------------------------------------------

            usage_days = subscription["usage_days"] or 0

            subscription["usage_days"] = usage_days

            usage_percentage = min(
                int((usage_days / 30) * 100),
                100
            )

            subscription["usage_percentage"] = (
                usage_percentage
            )

            # ---------------------------------------------
            # RECOMMENDATION
            # ---------------------------------------------

            if usage_days <= 3:

                subscription["recommendation"] = (
                    "Likely Unnecessary"
                )

                subscription["recommendation_icon"] = "⚠️"

                subscription["recommendation_class"] = (
                    "danger"
                )

                subscription["recommendation_text"] = (
                    f"Used only {usage_days} days "
                    "this month. Consider reviewing it."
                )

                low_usage_count += 1

                amount = float(
                    subscription["amount"]
                )

                if subscription["billing_cycle"] == "Monthly":

                    potential_monthly_savings += amount

                elif subscription["billing_cycle"] == "Yearly":

                    potential_monthly_savings += (
                        amount / 12
                    )

            elif usage_days <= 10:

                subscription["recommendation"] = (
                    "Low Usage"
                )

                subscription["recommendation_icon"] = "💡"

                subscription["recommendation_class"] = (
                    "warning"
                )

                subscription["recommendation_text"] = (
                    f"Used {usage_days} days this month. "
                    "Check whether the cost is worthwhile."
                )

            else:

                subscription["recommendation"] = (
                    "Frequently Used"
                )

                subscription["recommendation_icon"] = "✓"

                subscription["recommendation_class"] = (
                    "success"
                )

                subscription["recommendation_text"] = (
                    f"Used {usage_days} days this month. "
                    "This subscription appears useful."
                )

        # -------------------------------------------------
        # YEARLY SAVINGS
        # -------------------------------------------------

        potential_yearly_savings = (
            potential_monthly_savings * 12
        )

        # -------------------------------------------------
        # SAVINGS PERCENTAGE
        # -------------------------------------------------

        if monthly_spending > 0:

            savings_percentage = (
                potential_monthly_savings
                / monthly_spending
            ) * 100

        else:

            savings_percentage = 0

        # -------------------------------------------------
        # CLOSE DB
        # -------------------------------------------------

        cursor.close()
        connection.close()

        # -------------------------------------------------
        # RENDER
        # -------------------------------------------------

        return render_template(
            "dashboard.html",

            name=session["name"],

            active_count=active_count,

            monthly_spending=round(
                monthly_spending, 2
            ),

            yearly_spending=round(
                yearly_spending, 2
            ),

            potential_monthly_savings=round(
                potential_monthly_savings, 2
            ),

            potential_yearly_savings=round(
                potential_yearly_savings, 2
            ),

            savings_percentage=round(
                savings_percentage, 1
            ),

            upcoming_count=upcoming_count,

            low_usage_count=low_usage_count,

            subscriptions=subscriptions,

            category_labels=category_labels,

            category_values=category_values,

            expensive_subscription=(
                expensive_subscription
            )
        )

    except Exception as e:

        return "Dashboard Error: " + str(e)


# =========================================================
# ADD SUBSCRIPTION
# =========================================================

@app.route(
    "/add-subscription",
    methods=["GET", "POST"]
)
def add_subscription():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        service_name = request.form["service_name"]
        category = request.form["category"]
        amount = request.form["amount"]
        billing_cycle = request.form["billing_cycle"]
        start_date = request.form["start_date"]
        renewal_date = request.form["renewal_date"]
        usage_days = request.form["usage_days"]

        try:

            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO subscriptions
                (
                    user_id,
                    service_name,
                    category,
                    amount,
                    billing_cycle,
                    start_date,
                    renewal_date,
                    status,
                    usage_days
                )

                VALUES
                (
                    %s,%s,%s,%s,%s,%s,%s,%s,%s
                )
            """, (
                session["user_id"],
                service_name,
                category,
                amount,
                billing_cycle,
                start_date,
                renewal_date,
                "Active",
                usage_days
            ))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect("/dashboard")

        except Exception as e:

            return "Add Subscription Failed: " + str(e)

    return render_template(
        "add_subscription.html"
    )


# =========================================================
# EDIT SUBSCRIPTION
# =========================================================

@app.route(
    "/edit-subscription/<int:subscription_id>",
    methods=["GET", "POST"]
)
def edit_subscription(subscription_id):

    if "user_id" not in session:
        return redirect("/login")

    try:

        connection = get_connection()

        cursor = connection.cursor(
            dictionary=True
        )

        cursor.execute("""
            SELECT *
            FROM subscriptions
            WHERE subscription_id = %s
            AND user_id = %s
        """, (
            subscription_id,
            session["user_id"]
        ))

        subscription = cursor.fetchone()

        if not subscription:

            cursor.close()
            connection.close()

            return "Subscription not found"

        if request.method == "POST":

            service_name = request.form["service_name"]
            category = request.form["category"]
            amount = request.form["amount"]
            billing_cycle = request.form["billing_cycle"]
            start_date = request.form["start_date"]
            renewal_date = request.form["renewal_date"]
            status = request.form["status"]
            usage_days = request.form["usage_days"]

            cursor.execute("""
                UPDATE subscriptions

                SET
                    service_name = %s,
                    category = %s,
                    amount = %s,
                    billing_cycle = %s,
                    start_date = %s,
                    renewal_date = %s,
                    status = %s,
                    usage_days = %s

                WHERE subscription_id = %s
                AND user_id = %s
            """, (
                service_name,
                category,
                amount,
                billing_cycle,
                start_date,
                renewal_date,
                status,
                usage_days,
                subscription_id,
                session["user_id"]
            ))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect("/dashboard")

        cursor.close()
        connection.close()

        return render_template(
            "edit_subscription.html",
            subscription=subscription
        )

    except Exception as e:

        return "Edit Failed: " + str(e)


# =========================================================
# DELETE
# =========================================================

@app.route(
    "/delete-subscription/<int:subscription_id>"
)
def delete_subscription(subscription_id):

    if "user_id" not in session:
        return redirect("/login")

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM subscriptions

            WHERE subscription_id = %s
            AND user_id = %s
        """, (
            subscription_id,
            session["user_id"]
        ))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect("/dashboard")

    except Exception as e:

        return "Delete Failed: " + str(e)


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)