from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import EmailMessage
from django.utils import timezone
import random

# ----------------------------------------------------
# SEND OTP EMAIL
# ----------------------------------------------------
def send_otp_email(email, otp):
    email_message = EmailMessage(
        "Your OTP Verification Code",
        f"Your OTP Code is: {otp}\nThis OTP will expire in 5 minutes.",
        to=[email]
    )
    email_message.send()

# ----------------------------------------------------
# REGISTER + OTP VERIFY LOGIC
# ----------------------------------------------------
def register(request):
    context = {}

    if request.method == "POST":
        action = request.POST.get("action")

        # -------------------------------
        # 1️⃣ REGISTER FORM SUBMITTED
        # -------------------------------
        if action == "register":
            username = request.POST["username"]
            email = request.POST["email"]
            password = request.POST["password"]

            # VALIDATIONS
            if User.objects.filter(username=username).exists():
                messages.error(request, "Username already exists!")
            elif User.objects.filter(email=email).exists():
                messages.error(request, "Email already registered!")
            else:
                # SAVE TEMPORARILY IN SESSION
                request.session["reg_username"] = username
                request.session["reg_email"] = email
                request.session["reg_password"] = password

                # GENERATE OTP
                otp = str(random.randint(100000, 999999))
                request.session["reg_otp"] = otp
                request.session["otp_time"] = timezone.now().timestamp()

                # SEND EMAIL
                send_otp_email(email, otp)
                messages.success(request, "OTP sent to your email!")

                context = {"email": email, "show_otp": True}

        # -------------------------------
        # 2️⃣ VERIFY OTP
        # -------------------------------
        elif action == "verify_otp":
            email = request.POST["email"]
            entered_otp = request.POST["otp"]

            session_otp = request.session.get("reg_otp")
            otp_time = request.session.get("otp_time")

            if not session_otp:
                messages.error(request, "Session expired, please register again.")
                return redirect("register")

            # CHECK EXPIRY (5 mins)
            if timezone.now().timestamp() - otp_time > 300:
                messages.error(request, "OTP expired! Please request a new OTP.")
                context = {"email": email, "show_otp": True}
                return render(request, "register_otp.html", context)

            # OTP MATCH
            if entered_otp == session_otp:

                # CREATE USER NOW
                user = User.objects.create_user(
                    username=request.session["reg_username"],
                    email=email,
                    password=request.session["reg_password"]
                )
                user.save()

                # CLEAR SESSION
                for key in ["reg_username", "reg_email", "reg_password", "reg_otp", "otp_time"]:
                    request.session.pop(key, None)

                messages.success(request, "Email verified successfully!")

                # Redirect to Welcome Page
                return redirect("welcome")

            else:
                messages.error(request, "Incorrect OTP")
                context = {"email": email, "show_otp": True}

        # -------------------------------
        # 3️⃣ RESEND OTP
        # -------------------------------
        elif action == "resend_otp":
            email = request.POST["email"]

            if "reg_email" not in request.session:
                messages.error(request, "Session expired, please register again.")
                return redirect("register")

            otp = str(random.randint(100000, 999999))
            request.session["reg_otp"] = otp
            request.session["otp_time"] = timezone.now().timestamp()

            send_otp_email(email, otp)
            messages.success(request, "New OTP sent!")
            context = {"email": email, "show_otp": True}

    return render(request, "register_otp.html", context)

# ----------------------------------------------------
# WELCOME PAGE VIEW
# ----------------------------------------------------
def welcome(request):
    return render(request, "welcome.html")
