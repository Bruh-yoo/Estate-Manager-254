import AsyncStorage from '@react-native-async-storage/async-storage';
import * as SecureStore from 'expo-secure-store';

export interface StorageService {
  setToken(token: string): Promise<void>;
  getToken(): Promise<string | null>;
  clearToken(): Promise<void>;
  setCachedData(key: string, data: any, ttl?: number): Promise<void>;
  getCachedData(key: string): Promise<any | null>;
  clearCachedData(key: string): Promise<void>;
  getAllCachedData(): Promise<Record<string, any>>;
}

class SecureStorageService implements StorageService {
  // SecureStore keys must only contain alphanumeric characters, ".", "-", and "_".
  private readonly TOKEN_KEY = 'estate_auth_token';
  private readonly CACHE_KEY = '@estate:cache';

  async setToken(token: string): Promise<void> {
    await SecureStore.setItemAsync(this.TOKEN_KEY, token, {
      keychainAccessible: SecureStore.WHEN_UNLOCKED,
    });
  }

  async getToken(): Promise<string | null> {
    return await SecureStore.getItemAsync(this.TOKEN_KEY);
  }

  async clearToken(): Promise<void> {
    await SecureStore.deleteItemAsync(this.TOKEN_KEY);
  }
  
  async setCachedData(key: string, data: any, ttl?: number): Promise<void> {
    const cacheEntry = {
      data,
      timestamp: Date.now(),
      ttl: ttl ? ttl * 1000 : null,
    };
    await AsyncStorage.setItem(`${this.CACHE_KEY}:${key}`, JSON.stringify(cacheEntry));
  }
  
  async getCachedData(key: string): Promise<any | null> {
    const cached = await AsyncStorage.getItem(`${this.CACHE_KEY}:${key}`);
    if (!cached) return null;
    
    const { data, timestamp, ttl } = JSON.parse(cached);
    
    // Check TTL
    if (ttl && Date.now() - timestamp > ttl) {
      await AsyncStorage.removeItem(`${this.CACHE_KEY}:${key}`);
      return null;
    }
    
    return data;
  }
  
  async clearCachedData(key: string): Promise<void> {
    await AsyncStorage.removeItem(`${this.CACHE_KEY}:${key}`);
  }
  
  async getAllCachedData(): Promise<Record<string, any>> {
    const allItems = await AsyncStorage.getAllKeys();
    const cacheItems = allItems.filter(key => key.startsWith(this.CACHE_KEY));
    
    const result: Record<string, any> = {};
    for (const key of cacheItems) {
      const cached = await AsyncStorage.getItem(key);
      if (cached) {
        const keyName = key.replace(`${this.CACHE_KEY}:`, '');
        result[keyName] = JSON.parse(cached).data;
      }
    }
    
    return result;
  }
}

export const storageService = new SecureStorageService();