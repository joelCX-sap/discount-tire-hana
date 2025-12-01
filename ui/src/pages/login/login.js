// Import UI5 components needed for login page
import "@ui5/webcomponents/dist/Label.js";
import "@ui5/webcomponents/dist/Input.js";
import "@ui5/webcomponents/dist/Button.js";
import "@ui5/webcomponents/dist/MessageStrip.js";
import "@ui5/webcomponents/dist/Icon.js";

// Import authentication service
import { authService } from "../../services/auth.js";

export default function init() {
  const usernameInput = document.getElementById("username");
  const passwordInput = document.getElementById("password");
  const loginButton = document.getElementById("login-button");
  const loginError = document.getElementById("login-error");

  // Handle Enter key press in inputs
  const handleKeyPress = (event) => {
    if (event.key === "Enter") {
      handleLogin();
    }
  };

  usernameInput.addEventListener("keypress", handleKeyPress);
  passwordInput.addEventListener("keypress", handleKeyPress);

  // Handle login button click
  loginButton.addEventListener("click", handleLogin);

  // Login handler
  async function handleLogin() {
    // Clear previous errors
    loginError.style.display = "none";
    usernameInput.valueState = "None";
    passwordInput.valueState = "None";

    // Get values
    const username = usernameInput.value.trim();
    const password = passwordInput.value;

    // Validate inputs
    let hasError = false;

    if (!username) {
      usernameInput.valueState = "Error";
      hasError = true;
    }

    if (!password) {
      passwordInput.valueState = "Error";
      hasError = true;
    }

    if (hasError) {
      return;
    }

    // Show loading state
    loginButton.setAttribute("loading", "true");
    loginButton.disabled = true;
    loginButton.textContent = "Signing in...";

    try {
      // Attempt login
      const success = await authService.login(username, password);

      if (success) {
        // Login successful - redirect to main app
        loginButton.textContent = "Access granted!";
        setTimeout(() => {
          // The router will handle the redirect automatically
          window.location.href = "/rag-chat";
        }, 500);
      } else {
        // Login failed
        showError();
      }
    } catch (error) {
      console.error("Error during login:", error);
      showError();
    } finally {
      loginButton.removeAttribute("loading");
      loginButton.disabled = false;
      loginButton.textContent = "Sign In";
    }
  }

  function showError() {
    loginError.style.display = "block";
    usernameInput.valueState = "Error";
    passwordInput.valueState = "Error";
    
    // Shake animation
    loginError.style.animation = "none";
    setTimeout(() => {
      loginError.style.animation = "shake 0.5s";
    }, 10);
  }

  // Focus on username input on load
  setTimeout(() => {
    usernameInput.focus();
  }, 300);
}
