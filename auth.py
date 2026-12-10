
import streamlit as st
import re

from database import (
    initialize_database,
    register_student,
    login_student
)


def authentication_page():
    initialize_database()

    if "user" not in st.session_state:
        st.session_state.user = None

    if st.session_state.user is not None:
        return True

    st.title("🎓 VTU Campus Knowledge Assistant")
    st.caption("Your Personal AI Academic Assistant")

    login_tab, register_tab = st.tabs(
        ["Login", "Create Student Account"]
    )

    with login_tab:
        st.subheader("Login")

        email = st.text_input("Email Address", key="login_email")
        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login", type="primary"):
            if not email.strip() or not password:
                st.warning("Enter your email and password.")
            else:
                user = login_student(email, password)

                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

    with register_tab:
        st.subheader("Student Registration")

        name = st.text_input("Full Name", key="register_name")
        new_email = st.text_input(
            "Email Address",
            key="register_email"
        )
        new_password = st.text_input(
            "Create Password",
            type="password",
            key="register_password"
        )
        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_password"
        )

        if st.button("Register", type="primary"):
            if not name.strip() or not new_email.strip():
                st.warning("Please fill in all fields.")

            elif not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                new_email.strip()
            ):
                st.warning("Enter a valid email address.")

            elif len(new_password) < 8:
                st.warning("Password must contain at least 8 characters.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            else:
                success, message = register_student(
                    name,
                    new_email,
                    new_password
                )

                if success:
                    st.success(message + " Please login.")
                else:
                    st.error(message)

    return False


def logout_student():
    st.session_state.user = None
    st.rerun()
