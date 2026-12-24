import React from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  View,
  useWindowDimensions,
  type ViewStyle,
} from 'react-native';

interface ResponsiveScreenProps {
  children: React.ReactNode;
  scrollable?: boolean;
  style?: ViewStyle;
  maxContentWidth?: number;
}

/**
 * Orientation- and safe-area-aware screen wrapper for iPhone and Android.
 * Adapts padding and readable content width cleanly across portrait & landscape.
 */
export function ResponsiveScreen({
  children,
  scrollable = true,
  style,
  maxContentWidth = 680,
}: ResponsiveScreenProps) {
  const { width, height } = useWindowDimensions();
  const isLandscape = width > height;

  const content = (
    <View
      style={[
        styles.inner,
        {
          maxWidth: maxContentWidth,
          paddingHorizontal: isLandscape ? 24 : 16,
          paddingVertical: isLandscape ? 12 : 20,
        },
        style,
      ]}
    >
      {children}
    </View>
  );

  return (
    <SafeAreaView style={styles.safeArea}>
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        {scrollable ? (
          <ScrollView
            style={styles.flex}
            contentContainerStyle={styles.scrollContent}
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
          >
            {content}
          </ScrollView>
        ) : (
          <View style={styles.scrollContent}>{content}</View>
        )}
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#F4F7F8',
  },
  flex: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    alignItems: 'center',
  },
  inner: {
    width: '100%',
    flexGrow: 1,
  },
});
