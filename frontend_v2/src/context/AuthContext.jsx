import { createContext, useContext, useState, useEffect } from 'react';

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
    const [token, setToken] = useState(localStorage.getItem("prescripto_token"));
    const [isAuthenticated, setIsAuthenticated] = useState(!!token);

    const login = (newToken) => {
        localStorage.setItem("prescripto_token", newToken);
        setToken(newToken);
        setIsAuthenticated(true);
    };

    const logout = () => {
        localStorage.removeItem("prescripto_token");
        setToken(null);
        setIsAuthenticated(false);
    };

    // Sync with localStorage across tabs/windows
    useEffect(() => {
        const handleStorageChange = () => {
            const storedToken = localStorage.getItem("prescripto_token");
            if (storedToken !== token) {
                setToken(storedToken);
                setIsAuthenticated(!!storedToken);
            }
        };

        window.addEventListener('storage', handleStorageChange);
        return () => window.removeEventListener('storage', handleStorageChange);
    }, [token]);

    return (
        <AuthContext.Provider value={{ token, isAuthenticated, login, logout }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};
