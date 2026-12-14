import React, { createContext, useContext, useState } from 'react';
import api from '../api';
import { leerSesionEquipo, guardarSesionEquipo, borrarSesionEquipo } from '../sesion';

const TeamContext = createContext();

const aEquipo = (sesion) => (sesion ? { name: sesion.name, id: sesion.id, proposalId: sesion.proposalId } : null);

export const TeamProvider = ({ children }) => {
    // La sesión guardada se lee una sola vez, al montar
    const [team, setTeam] = useState(() => aEquipo(leerSesionEquipo()));

    const loginTeam = async (pin) => {
        // El PIN va en el cuerpo, no en la URL (no queda en historiales ni registros)
        const response = await api.post('/auth/team/login', { pin });
        const { access_token, team_name, team_id, proposal_id } = response.data;
        const sesion = { token: access_token, name: team_name, id: team_id, proposalId: proposal_id };
        guardarSesionEquipo(sesion);
        setTeam(aEquipo(sesion));
        return true;
    };

    const logoutTeam = () => {
        borrarSesionEquipo();
        setTeam(null);
    };

    return (
        <TeamContext.Provider value={{ team, loginTeam, logoutTeam, loading: false }}>
            {children}
        </TeamContext.Provider>
    );
};

export const useTeam = () => useContext(TeamContext);
