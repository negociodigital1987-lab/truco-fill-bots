import { useCallback } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";

export const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const pts = (n) => `${(n || 0).toLocaleString("pt-BR")} pts`;

export const errMsg = (e) => {
  const d = e?.response?.data?.detail;
  if (!d) return "Algo deu errado. Tente novamente.";
  if (typeof d === "string") return d;
  if (d.message) return d.message;
  return "Dados inválidos.";
};

export function useApi() {
  const { getToken } = useAuth();
  return useCallback(
    async (method, path, data) => {
      const token = await getToken();
      const res = await axios({ method, url: `${API}${path}`, data, headers: token ? { Authorization: `Bearer ${token}` } : {} });
      return res.data;
    },
    [getToken]
  );
}
