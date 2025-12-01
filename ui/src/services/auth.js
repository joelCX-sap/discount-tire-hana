/**
 * Authentication Service
 * Handles user authentication and session management
 */

class AuthService {
  constructor() {
    this.isAuthenticated = false;
    this.currentUser = null;
    this.storageKey = "discount_tire_auth";
    
    // Valid credentials
    this.validCredentials = {
      username: "SHOP_User",
      password: "Cultivat3"
    };

    // Check for existing session on initialization
    this.checkExistingSession();
  }

  /**
   * Check if user has an existing valid session
   */
  checkExistingSession() {
    try {
      const sessionData = localStorage.getItem(this.storageKey);
      if (sessionData) {
        const session = JSON.parse(sessionData);
        
        // Verify session is still valid (check timestamp if needed)
        if (session.username && session.timestamp) {
          this.isAuthenticated = true;
          this.currentUser = session.username;
          return true;
        }
      }
    } catch (error) {
      console.error("Error checking session:", error);
    }
    return false;
  }

  /**
   * Attempt to login with provided credentials
   * @param {string} username - Username
   * @param {string} password - Password
   * @returns {Promise<boolean>} - True if login successful
   */
  async login(username, password) {
    // Simulate API call delay
    await new Promise(resolve => setTimeout(resolve, 800));

    // Validate credentials
    if (
      username === this.validCredentials.username &&
      password === this.validCredentials.password
    ) {
      // Successful login
      this.isAuthenticated = true;
      this.currentUser = username;

      // Store session
      const sessionData = {
        username: username,
        timestamp: new Date().getTime(),
        loginTime: new Date().toISOString()
      };

      try {
        localStorage.setItem(this.storageKey, JSON.stringify(sessionData));
      } catch (error) {
        console.error("Error storing session:", error);
      }

      return true;
    }

    // Failed login
    return false;
  }

  /**
   * Logout current user
   */
  logout() {
    this.isAuthenticated = false;
    this.currentUser = null;

    try {
      localStorage.removeItem(this.storageKey);
    } catch (error) {
      console.error("Error removing session:", error);
    }

    // Redirect to login page
    window.location.href = "/login";
  }

  /**
   * Check if user is currently authenticated
   * @returns {boolean}
   */
  isUserAuthenticated() {
    return this.isAuthenticated;
  }

  /**
   * Get current user information
   * @returns {string|null}
   */
  getCurrentUser() {
    return this.currentUser;
  }

  /**
   * Require authentication - redirect to login if not authenticated
   * @returns {boolean} - True if authenticated, false otherwise
   */
  requireAuth() {
    if (!this.isAuthenticated) {
      // Store intended destination
      const currentPath = window.location.pathname;
      if (currentPath !== "/login") {
        sessionStorage.setItem("redirect_after_login", currentPath);
      }
      
      // Redirect to login
      window.location.href = "/login";
      return false;
    }
    return true;
  }

  /**
   * Get redirect path after login
   * @returns {string}
   */
  getRedirectPath() {
    const redirect = sessionStorage.getItem("redirect_after_login");
    sessionStorage.removeItem("redirect_after_login");
    return redirect || "/rag-chat";
  }
}

// Create singleton instance
export const authService = new AuthService();
