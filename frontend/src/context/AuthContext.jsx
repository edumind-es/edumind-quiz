import React, { createContext, useContext, useState } from 'react';
import api from '../api';
import { leerSesionDocente, guardarSesionDocente, borrarSesionDocente } from '../sesion';

const AuthContext = createContext();

const aUsuario = (sesion) => (sesion ? { role: sesion.role, name: sesion.name } : null);

export const AuthProvider = ({ children }) => {
    // La sesión guardada se lee una sola vez, al montar
    const [user, setUser] = useState(() => aUsuario(leerSesionDocente()));

    const loginTeacher = async (usernameOrEmail, password) => {
        // Formulario codificado: usuario y contraseña con caracteres especiales llegan íntegros
        const cuerpo = new URLSearchParams({ username: usernameOrEmail, password });
        const response = await api.post('/auth/token', cuerpo.toString(), {
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
        });
        const { access_token, role, username } = response.data;
        const sesion = { token: access_token, role, name: username || usernameOrEmail };
        guardarSesionDocente(sesion);
        setUser(aUsuario(sesion));
    };

    const registerTeacher = async (username, password, email = null) => {
        const payload = { username, password };
        if (email) payload.email = email;
        await api.post('/auth/register', payload);
        await loginTeacher(username, password);
    };

    const logout = () => {
        borrarSesionDocente();
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, loginTeacher, registerTeacher, logout, loading: false }}>
            {children}
        </AuthContext.Provider>
    );
};

export const useAuth = () => useContext(AuthContext);
