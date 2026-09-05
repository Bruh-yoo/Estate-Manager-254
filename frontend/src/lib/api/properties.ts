/**
 * Properties API — plot/property CRUD
 */

import { apiClient } from './client';
import type { PlotDetailResponse, PlotResponse } from '@/types';

export interface PropertyListParams {
  skip?: number;
  limit?: number;
}

export type PlotCreatePayload = {
  plot_number: string;
  block?: string;
  size_sq_m?: number;
  size_sq_f?: number;
  category: string;
  type?: string;
  status?: string;
  coordinates?: Record<string, number>;
  amenities?: string[];
};

export type PlotUpdatePayload = Partial<PlotCreatePayload>;

export const propertiesApi = {
  list(params: PropertyListParams = {}): Promise<PlotResponse[]> {
    const { skip = 0, limit = 100 } = params;
    return apiClient.get<PlotResponse[]>('/properties', {
      params: { skip, limit },
    });
  },

  getById(id: number): Promise<PlotDetailResponse> {
    return apiClient.get<PlotDetailResponse>(`/properties/${id}`);
  },

  create(data: PlotCreatePayload): Promise<PlotResponse> {
    return apiClient.post<PlotResponse>('/properties', data);
  },

  update(id: number, data: PlotUpdatePayload): Promise<PlotResponse> {
    return apiClient.put<PlotResponse>(`/properties/${id}`, data);
  },

  delete(id: number): Promise<void> {
    return apiClient.delete<void>(`/properties/${id}`);
  },

  search(plotNumber: string): Promise<PlotResponse[]> {
    return apiClient
      .get<PlotResponse[]>('/properties', {
        params: { skip: 0, limit: 50 },
      })
      .then(plots =>
        plots.filter(plot => plot.plot_number.toLowerCase().includes(plotNumber.toLowerCase()))
      );
  },
};

export default propertiesApi;
