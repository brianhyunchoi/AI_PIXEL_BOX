
# =====================================================
# AI PIXEL BOX - VERSION 4.0
# Turn words into physical art.
#
# Cloudflare Workers AI
# Arduino UNO Q - LED Matrix Frame
# HDMI Monitor - Interactive WebUI
# =====================================================

from arduino.app_utils import App, Bridge, Frame
from arduino.app_bricks.web_ui import WebUI

import numpy as np
import json
import threading

from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError


# =====================================================
# 1. CONFIGURATION
# =====================================================

# Your existing Cloudflare Worker.
# No modification is required.

WORKER_URL = (
    "https://ai-pixel-box.brian-hyun-choi.workers.dev/"
)

# Arduino UNO Q LED matrix dimensions.
ROWS = 8
COLS = 13

# Maximum Cloudflare request timeout.
TIMEOUT = 45

# Initialize Arduino WebUI.
# Default web server port is 7000.
ui = WebUI()

# Prevent simultaneous hardware operations.
lock = threading.Lock()


# =====================================================
# 2. REQUEST AI ARTWORK FROM CLOUDFLARE
# =====================================================

def generate_art(prompt):

    # Convert the artwork description into a URL.
    # Supports English, Korean, and other languages.
    query = urlencode({
        "prompt": prompt
    })

    url = f"{WORKER_URL}?{query}"

    # Preserve the working HTTP headers.
    # These resolved the previous HTTP 403 problem.
    headers = {
        "User-Agent": "AI-Pixel-Box-UNO-Q/3.1",
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "no-cache"
    }

    # Use the previously successful GET request.
    request = Request(
        url,
        headers=headers,
        method="GET"
    )

    print("\nRequesting AI artwork...")
    print("Prompt:", prompt)

    try:

        # Request artwork from Cloudflare Workers AI.
        with urlopen(
            request,
            timeout=TIMEOUT
        ) as response:

            print("HTTP Status:", response.status)

            # Convert the JSON response into a dictionary.
            result = json.load(response)

        # Check whether AI generation succeeded.
        if not result.get("success"):

            raise RuntimeError(
                result.get(
                    "error",
                    "AI generation failed"
                )
            )

        print("Cloudflare AI generation successful!")

        return result

    except HTTPError as error:

        # Print detailed Cloudflare HTTP errors.
        details = error.read().decode(
            "utf-8",
            errors="replace"
        )

        print("HTTP Error:", error.code)

        print(
            "Cloudflare Ray ID:",
            error.headers.get(
                "CF-Ray",
                "Unavailable"
            )
        )

        print(details[:2000])

        raise RuntimeError(
            f"Cloudflare HTTP {error.code}"
        ) from error

    except URLError as error:

        # Handle internet connection problems.
        raise RuntimeError(
            f"Network error: {error.reason}"
        ) from error


# =====================================================
# 3. VALIDATE LED PIXEL DATA
# =====================================================

def validate_pixels(pixels):

    # The physical matrix must contain exactly 8 rows.
    if not isinstance(pixels, list):

        raise ValueError(
            "Pixel data must be a list"
        )

    if len(pixels) != ROWS:

        raise ValueError(
            "Invalid number of rows"
        )

    for row in pixels:

        # Each row must contain exactly 13 LEDs.
        if not isinstance(row, list):

            raise ValueError("Invalid pixel row")

        if len(row) != COLS:

            raise ValueError(
                "Invalid number of columns"
            )

        # Arduino LED brightness must be 0 to 7.
        for pixel in row:

            if type(pixel) is not int:

                raise ValueError(
                    "Invalid pixel data type"
                )

            if not 0 <= pixel <= 7:

                raise ValueError(
                    "Invalid brightness value"
                )

    print("Pixel validation successful!")


# =====================================================
# 4. UPDATE PHYSICAL ARDUINO LED MATRIX
# =====================================================

def display_art(pixels):

    # Validate all 104 pixels.
    validate_pixels(pixels)

    # Convert Python lists into a NumPy array.
    frame_array = np.array(
        pixels,
        dtype=np.uint8
    )

    # Create an Arduino LED Matrix Frame.
    frame = Frame(frame_array)

    # Convert the frame to Arduino's byte format.
    frame_bytes = frame.to_board_bytes()

    # Send the data to the STM32 microcontroller.
    # The original LED Matrix Frame sketch
    # already provides the draw function.
    Bridge.call("draw", frame_bytes)

    print("Physical LED matrix updated!")

    # Print the artwork in the App Lab console.
    print("\nPixel artwork:")

    for row in pixels:

        print("".join(
            "#" if pixel > 0 else "."
            for pixel in row
        ))


# =====================================================
# 5. WEB API - GENERATE AI ARTWORK
# =====================================================

def api_generate(prompt: str):

    try:

        # Validate the user input.
        prompt = prompt.strip()[:300]

        if not prompt:

            raise ValueError(
                "Enter an artwork description"
            )

        with lock:

            # Generate artwork with Cloudflare AI.
            result = generate_art(prompt)

            # Update the physical Arduino LED matrix.
            display_art(result["pixels"])

            # Print AI performance information.
            print(
                "Active pixels:",
                result.get("active_pixels")
            )

            print(
                "AI Latency:",
                result.get("latency"),
                "ms"
            )

            usage = result.get("usage") or {}

            print(
                "Neurons:",
                usage.get("neurons")
            )

            # Return identical artwork to the monitor.
            return result

    except Exception as error:

        print("ERROR:", str(error))

        return {
            "success": False,
            "error": str(error)
        }


# =====================================================
# 6. WEB API - LOCAL HARDWARE TEST
# =====================================================

def api_test():

    try:

        # A predefined heart for testing.
        # This does not require an internet connection.
        heart = [
            "0000000000000",
            "0011100011100",
            "0111110111110",
            "0111111111110",
            "0011111111100",
            "0001111111000",
            "0000111110000",
            "0000001000000"
        ]

        # Convert binary data into brightness values.
        pixels = [
            [7 if bit == "1" else 0 for bit in row]
            for row in heart
        ]

        with lock:

            # Display the heart on the physical Arduino.
            display_art(pixels)

        print("Hardware test successful!")

        # Send identical pixels to the HDMI monitor.
        return {
            "success": True,
            "source": "Local Hardware Test",
            "prompt": "Test Heart",
            "pixels": pixels,
            "latency": 0
        }

    except Exception as error:

        print("Hardware test error:", str(error))

        return {
            "success": False,
            "error": str(error)
        }


# =====================================================
# 7. WEB API - CLEAR BOTH DISPLAYS
# =====================================================

def api_clear():

    try:

        # Create an empty 13 x 8 matrix.
        pixels = [
            [0] * COLS
            for _ in range(ROWS)
        ]

        with lock:

            # Turn off all physical LEDs.
            display_art(pixels)

        # Turn off all virtual LEDs.
        return {
            "success": True,
            "source": "Local Control",
            "pixels": pixels,
            "prompt": "Display Cleared"
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }


# =====================================================
# 8. REGISTER WEB API ENDPOINTS
# =====================================================

# Browser requests AI-generated artwork.
ui.expose_api(
    "GET",
    "/api/generate",
    api_generate
)

# Browser requests a local hardware test.
ui.expose_api(
    "POST",
    "/api/test",
    api_test
)

# Browser requests that both displays be cleared.
ui.expose_api(
    "POST",
    "/api/clear",
    api_clear
)


# =====================================================
# 9. START AI PIXEL BOX
# =====================================================

print("====================================")
print("AI PIXEL BOX - Version 4.0")
print("Turn words into physical art.")
print("====================================")

print("Cloudflare Workers AI configured.")
print("Arduino LED Matrix configured.")
print("WebUI starting...")
print("Open http://localhost:7000")
print("Ready to generate AI artwork.")

# Keep the application running.
App.run()
