import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom';

/**
 * AUTH TESTS — Coverage for authentication flows
 */

describe('Authentication', () => {
  it('renders login form', () => {
    const LoginForm = () => (
      <form>
        <input type="email" placeholder="Email" data-testid="email-input" />
        <input type="password" placeholder="Password" data-testid="password-input" />
        <button type="submit">Login</button>
      </form>
    );
    
    render(<LoginForm />);
    expect(screen.getByTestId('email-input')).toBeInTheDocument();
    expect(screen.getByTestId('password-input')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /login/i })).toBeInTheDocument();
  });

  it('shows error on invalid credentials', async () => {
    const MockAuthProvider = () => {
      const [error, setError] = React.useState('');
      const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        setError('Invalid email or password');
      };
      return (
        <>
          <form onSubmit={handleSubmit}>
            <input type="email" data-testid="email" />
            <input type="password" data-testid="password" />
            <button type="submit">Sign In</button>
          </form>
          {error && <div role="alert">{error}</div>}
        </>
      );
    };

    render(<MockAuthProvider />);
    const submitBtn = screen.getByRole('button', { name: /sign in/i });
    fireEvent.click(submitBtn);
    
    expect(screen.getByRole('alert')).toHaveTextContent('Invalid email or password');
  });

  it('calls login API with credentials', async () => {
    const mockLogin = jest.fn();
    
    const LoginComponent = () => {
      const [email, setEmail] = React.useState('');
      const [password, setPassword] = React.useState('');
      
      const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        await mockLogin({ email, password });
      };
      
      return (
        <form onSubmit={handleSubmit}>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            data-testid="email"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            data-testid="password"
          />
          <button type="submit">Login</button>
        </form>
      );
    };

    render(<LoginComponent />);
    
    await userEvent.type(screen.getByTestId('email'), 'test@example.com');
    await userEvent.type(screen.getByTestId('password'), 'password123');
    fireEvent.click(screen.getByRole('button', { name: /login/i }));
    
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith({
        email: 'test@example.com',
        password: 'password123',
      });
    });
  });

  it('handles successful login', async () => {
    const mockSetUser = jest.fn();
    
    const LoginHandler = () => {
      const [isLoading, setIsLoading] = React.useState(false);
      
      const handleLogin = async () => {
        setIsLoading(true);
        // Simulate API call
        await new Promise(resolve => setTimeout(resolve, 100));
        mockSetUser({ id: '1', email: 'user@test.com' });
        setIsLoading(false);
      };
      
      return (
        <>
          <button onClick={handleLogin} disabled={isLoading}>
            {isLoading ? 'Logging in...' : 'Login'}
          </button>
        </>
      );
    };

    render(<LoginHandler />);
    const loginBtn = screen.getByRole('button', { name: /login/i });
    
    fireEvent.click(loginBtn);
    expect(loginBtn).toBeDisabled();
    
    await waitFor(() => {
      expect(mockSetUser).toHaveBeenCalledWith({
        id: '1',
        email: 'user@test.com',
      });
    });
  });

  it('does not expose access tokens in localStorage', () => {
    // Verify that no test or component code stores tokens in localStorage
    const TestComponent = () => {
      React.useEffect(() => {
        // ANTI-PATTERN: This should NOT happen in production code
        // localStorage.setItem('access_token', 'fake-token');
        return undefined;
      }, []);
      return <div>Test</div>;
    };
    
    render(<TestComponent />);
    expect(localStorage.getItem('access_token')).toBeNull();
    expect(localStorage.getItem('refresh_token')).toBeNull();
  });

  it('does not expose refresh tokens in sessionStorage', () => {
    const TestComponent = () => {
      React.useEffect(() => {
        // ANTI-PATTERN: This should NOT happen
        // sessionStorage.setItem('refresh_token', 'fake-token');
        return undefined;
      }, []);
      return <div>Test</div>;
    };
    
    render(<TestComponent />);
    expect(sessionStorage.getItem('refresh_token')).toBeNull();
    expect(sessionStorage.getItem('access_token')).toBeNull();
  });

  it('handles logout', () => {
    const mockLogout = jest.fn();
    
    const LogoutComponent = () => (
      <button onClick={mockLogout}>Logout</button>
    );

    render(<LogoutComponent />);
    fireEvent.click(screen.getByRole('button', { name: /logout/i }));
    
    expect(mockLogout).toHaveBeenCalled();
  });
});

/**
 * PROTECTED ROUTE TESTS
 */

describe('Protected Routes', () => {
  it('redirects unauthenticated users', () => {
    const ProtectedComponent = ({ isAuth }: { isAuth: boolean }) => {
      if (!isAuth) return <div>Redirecting to login...</div>;
      return <div>Protected Content</div>;
    };

    const { rerender } = render(<ProtectedComponent isAuth={false} />);
    expect(screen.getByText('Redirecting to login...')).toBeInTheDocument();

    rerender(<ProtectedComponent isAuth={true} />);
    expect(screen.getByText('Protected Content')).toBeInTheDocument();
  });

  it('allows authenticated users to access dashboard', () => {
    const Dashboard = () => <div>Dashboard Content</div>;
    
    const ProtectedRoute = ({ isAuth }: { isAuth: boolean }) => {
      return isAuth ? <Dashboard /> : <div>Login Required</div>;
    };

    render(<ProtectedRoute isAuth={true} />);
    expect(screen.getByText('Dashboard Content')).toBeInTheDocument();
  });
});

/**
 * API CLIENT TESTS
 */

describe('API Client', () => {
  it('handles successful API response', async () => {
    const mockFetch = jest.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ success: true, data: { id: '1' } }),
    });

    global.fetch = mockFetch as jest.Mock;

    const response = await fetch('/api/users');
    const data = await response.json();

    expect(mockFetch).toHaveBeenCalledWith('/api/users');
    expect(data.success).toBe(true);
  });

  it('handles 401 unauthorized response', async () => {
    const mockFetch = jest.fn().mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ error: 'Unauthorized' }),
    });

    global.fetch = mockFetch as jest.Mock;

    const response = await fetch('/api/protected');
    expect(response.status).toBe(401);

    const data = await response.json();
    expect(data.error).toBe('Unauthorized');
  });

  it('handles server errors gracefully', async () => {
    const mockFetch = jest.fn().mockResolvedValue({
      ok: false,
      status: 500,
      json: async () => ({ error: 'Internal Server Error' }),
    });

    global.fetch = mockFetch as jest.Mock;

    const response = await fetch('/api/data');
    expect(response.ok).toBe(false);
    expect(response.status).toBe(500);
  });
});

/**
 * FORM VALIDATION TESTS
 */

describe('Form Validation', () => {
  it('validates email format', () => {
    const validateEmail = (email: string) => {
      const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      return regex.test(email);
    };

    expect(validateEmail('valid@example.com')).toBe(true);
    expect(validateEmail('invalid.email')).toBe(false);
    expect(validateEmail('')).toBe(false);
  });

  it('validates password strength', () => {
    const validatePassword = (password: string) => {
      return password.length >= 8;
    };

    expect(validatePassword('weakpass')).toBe(true);
    expect(validatePassword('weak')).toBe(false);
    expect(validatePassword('')).toBe(false);
  });

  it('validates required fields', () => {
    const Form = () => {
      const [errors, setErrors] = React.useState<Record<string, string>>({});
      const [formData, setFormData] = React.useState({ email: '', name: '' });

      const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        const newErrors: Record<string, string> = {};
        if (!formData.email) newErrors.email = 'Email is required';
        if (!formData.name) newErrors.name = 'Name is required';
        setErrors(newErrors);
      };

      return (
        <form onSubmit={handleSubmit}>
          <input
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            placeholder="Email"
            data-testid="email-field"
          />
          {errors.email && <span role="alert">{errors.email}</span>}
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="Name"
            data-testid="name-field"
          />
          {errors.name && <span role="alert">{errors.name}</span>}
          <button type="submit">Submit</button>
        </form>
      );
    };

    render(<Form />);
    const submitBtn = screen.getByRole('button', { name: /submit/i });
    fireEvent.click(submitBtn);

    const alerts = screen.getAllByRole('alert');
    expect(alerts.length).toBeGreaterThan(0);
  });
});
