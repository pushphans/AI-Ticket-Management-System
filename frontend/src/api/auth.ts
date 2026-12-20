import type { TokenPair, UserRead } from "@/types/api";
import { client } from "./client";

export const authApi = {
  register: async (data: {
    email: string;
    full_name: string;
    password: string;
  }): Promise<TokenPair> => (await client.post("/auth/register", data)).data,

  login: async (email: string, password: string): Promise<TokenPair> =>
    (await client.post("/auth/login", { email, password })).data,

  me: async (): Promise<UserRead> => (await client.get("/auth/me")).data,

  changePassword: async (currentPassword: string, newPassword: string): Promise<void> => {
    await client.post("/auth/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
    });
  },
};