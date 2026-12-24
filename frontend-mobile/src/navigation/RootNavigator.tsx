/**
 * Estate Manager Mobile App - React Native
 * Main navigation and app structure
 */

import React, { useState, useEffect } from 'react';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { ActivityIndicator, SafeAreaView, View, useWindowDimensions } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { AuthContext } from '../context/AuthContext';
import * as AuthService from '../services/AuthService';
import * as SyncService from '../services/SyncService';

const Stack = createStackNavigator();
const Tab = createBottomTabNavigator();

// Import screens
import LoginScreen from '../screens/auth/LoginScreen';
import BiometricScreen from '../screens/auth/BiometricScreen';
import DashboardScreen from '../screens/home/DashboardScreen';
import ProfileScreen from '../screens/member/ProfileScreen';
import ContributionScreen from '../screens/member/ContributionScreen';
import PaymentScreen from '../screens/member/PaymentScreen';
import TransactionScreen from '../screens/finance/TransactionScreen';
import StatementScreen from '../screens/finance/StatementScreen';
import SettingsScreen from '../screens/settings/SettingsScreen';
import NotificationsScreen from '../screens/home/NotificationsScreen';

/**
 * Authentication Stack Navigator
 * Used when user is not authenticated
 */
function AuthNavigator() {
  return (
    <Stack.Navigator
      screenOptions={{
        headerShown: false,
        animationEnabled: true,
      }}
    >
      <Stack.Screen
        name="Login"
        component={LoginScreen}
        options={{
          title: 'Estate Manager',
        }}
      />
      <Stack.Screen
        name="Biometric"
        component={BiometricScreen}
        options={{
          title: 'Verify Identity',
        }}
      />
    </Stack.Navigator>
  );
}

/**
 * Member Portal Tab Navigator
 * Used when user is authenticated
 */
function MemberPortalNavigator() {
  const { width, height } = useWindowDimensions();
  const isLandscape = width > height;

  return (
    <Tab.Navigator
      screenOptions={{
        headerShown: true,
        tabBarActiveTintColor: '#2E7D32',
        tabBarInactiveTintColor: '#757575',
        tabBarLabelPosition: isLandscape ? 'beside-icon' : 'below-icon',
        tabBarStyle: {
          minHeight: isLandscape ? 48 : 56,
        },
      }}
    >
      <Tab.Screen
        name="DashboardTab"
        component={DashboardScreen}
        options={{
          title: 'Dashboard',
          tabBarLabel: 'Home',
          tabBarIcon: ({ color }) => <View style={{ width: 24, height: 24, backgroundColor: color }} />,
        }}
      />
      <Tab.Screen
        name="ContributionTab"
        component={ContributionScreen}
        options={{
          title: 'Contributions',
          tabBarLabel: 'Contributions',
          tabBarIcon: ({ color }) => <View style={{ width: 24, height: 24, backgroundColor: color }} />,
        }}
      />
      <Tab.Screen
        name="TransactionTab"
        component={TransactionScreen}
        options={{
          title: 'Transactions',
          tabBarLabel: 'Transactions',
          tabBarIcon: ({ color }) => <View style={{ width: 24, height: 24, backgroundColor: color }} />,
        }}
      />
      <Tab.Screen
        name="ProfileTab"
        component={ProfileScreen}
        options={{
          title: 'Profile',
          tabBarLabel: 'Profile',
          tabBarIcon: ({ color }) => <View style={{ width: 24, height: 24, backgroundColor: color }} />,
        }}
      />
    </Tab.Navigator>
  );
}

/**
 * Main Navigation Container
 * Handles authentication state and navigation routing
 */
export function RootNavigator() {
  const [state, dispatch] = React.useReducer(
    (prevState, action) => {
      switch (action.type) {
        case 'RESTORE_TOKEN':
          return {
            ...prevState,
            userToken: action.token,
            isLoading: false,
          };
        case 'SIGN_IN':
          return {
            ...prevState,
            isSignout: false,
            userToken: action.token,
          };
        case 'SIGN_OUT':
          return {
            ...prevState,
            isSignout: true,
            userToken: null,
          };
        case 'SIGN_UP':
          return {
            ...prevState,
            isSignout: false,
            userToken: action.token,
          };
      }
    },
    {
      isLoading: true,
      isSignout: false,
      userToken: null,
    }
  );

  useEffect(() => {
    const bootstrapAsync = async () => {
      let userToken;
      try {
        // Restore token stored in persistence layer (AsyncStorage)
        userToken = await AuthService.getStoredToken();
        
        // Initialize offline sync service
        await SyncService.initialize();
      } catch (e) {
        // Catching any error and restoring state
        console.error('Failed to restore token:', e);
      }

      dispatch({ type: 'RESTORE_TOKEN', token: userToken });
    };

    bootstrapAsync();
  }, []);

  const authContext = React.useMemo(
    () => ({
      signIn: async (credentials) => {
        try {
          const response = await AuthService.login(credentials);
          dispatch({ type: 'SIGN_IN', token: response.token });
        } catch (error) {
          throw error;
        }
      },
      signUp: async (credentials) => {
        try {
          const response = await AuthService.register(credentials);
          dispatch({ type: 'SIGN_UP', token: response.token });
        } catch (error) {
          throw error;
        }
      },
      signOut: async () => {
        try {
          await AuthService.logout();
          dispatch({ type: 'SIGN_OUT' });
        } catch (error) {
          console.error('Sign out error:', error);
        }
      },
    }),
    []
  );

  if (state.isLoading) {
    return (
      <SafeAreaProvider>
        <SafeAreaView style={{ flex: 1, justifyContent: 'center', alignItems: 'center' }}>
          <ActivityIndicator size="large" color="#2E7D32" />
        </SafeAreaView>
      </SafeAreaProvider>
    );
  }

  return (
    <SafeAreaProvider>
      <AuthContext.Provider value={authContext}>
        <NavigationContainer>
          <Stack.Navigator screenOptions={{ headerShown: false }}>
            {state.userToken == null ? (
              <Stack.Screen
                name="Auth"
                component={AuthNavigator}
                options={{
                  animationEnabled: false,
                }}
              />
            ) : (
              <Stack.Screen
                name="Root"
                component={MemberPortalNavigator}
                options={{
                  animationEnabled: false,
                }}
              />
            )}
          </Stack.Navigator>
        </NavigationContainer>
      </AuthContext.Provider>
    </SafeAreaProvider>
  );
}

export default RootNavigator;
