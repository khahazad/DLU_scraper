import os
from playwright.sync_api import Playwright

def login(playwright: Playwright):
    print("login")

    email = os.getenv("APP_EMAIL")
    password = os.getenv("APP_PASSWORD")

    browser = playwright.chromium.launch(
        headless=True,
        args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
        ],
    )

    context = browser.new_context(
        java_script_enabled=True,
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1366, "height": 768},
        screen={"width": 1366, "height": 768},
        device_scale_factor=1,
        is_mobile=False,
        has_touch=False,
        locale="en-US",
        timezone_id="Europe/Paris",
        color_scheme="light",
        extra_http_headers={
            "Accept-Language": "en-US,en;q=0.9,fr-FR;q=0.8,fr;q=0.7",
        },
    )

    # Reduce bandwidth
    #context.route("**/*", lambda route, request: (
    #    route.abort()
    #    if request.resource_type in ["image", "stylesheet"]
    #    else route.continue_()
    #))
    page = context.new_page()
    page.goto("https://demonicscans.org/signin.php", wait_until="domcontentloaded")

    html = page.content()
    title = page.title()

    # --- CASE 0: Cloudflare before login ---
    if (
        title == "Just a moment..."
        #or "challenges.cloudflare.com" in html
        #or "/cdn-cgi/challenge-platform/" in html
    ):
        context.close()
        browser.close()

        raise RuntimeError(
            f"Cloudflare detected before login\n"
            f"Current URL: {page.url}\n"
            f"Page title: {title}\n"
            #f"Page content (first 10000 chars):\n{html[:10000]}"
        )

    # --- CASE 1: Already signed in ---
    if page.locator("text=You are already signed in").is_visible():
        print("Already signed in")
        return browser, context

    login_form = page.locator("text=Sign in to your account")

    # --- CASE 2: Login form available ---
    if login_form.is_visible():
        print("Signing in to your account")

        page.fill("input[type='email']", email)
        page.fill("input[type='password']", password)
        page.get_by_role("button", name="Sign in").click()

        # Give the page a moment to update the DOM
        page.wait_for_timeout(3000)

        html = page.content()
        title = page.title()

        print("After login URL:", page.url)
        print("After login title:", title)

        # --- CASE 3: Cloudflare after login ---
        if (
            title == "Just a moment..."
            or "challenges.cloudflare.com" in html
            or "/cdn-cgi/challenge-platform/" in html
        ):
            context.close()
            browser.close()

            raise RuntimeError(
                f"Cloudflare detected after login\n"
                f"Current URL: {page.url}\n"
                f"Page title: {title}\n"
                #f"Page content (first 10000 chars):\n{html[:10000]}"
            )

        # --- CASE 4: Login failed ---
        if login_form.is_visible():
            print("Login failed: login form still visible")
            context.close()
            browser.close()
            return None, None

        print("Login successful")
        return browser, context

    # --- ANY OTHER CASE ---
    html = page.content()

    context.close()
    browser.close()

    raise RuntimeError(
        f"Login page not available\n"
        f"Current URL: {page.url}\n"
        f"Page title: {page.title()}\n"
        f"Page content (first 10000 chars):\n{html[:10000]}"
    )
