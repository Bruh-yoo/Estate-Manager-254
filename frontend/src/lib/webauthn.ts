import { authApi } from '@/lib/api/auth';

export function isWebAuthnSupported(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.PublicKeyCredential !== 'undefined' &&
    typeof navigator !== 'undefined' &&
    Boolean(navigator.credentials)
  );
}

export function bufferToBase64url(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.byteLength; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

export function base64urlToUint8Array(base64url: string): Uint8Array<ArrayBuffer> {
  const padded = base64url.replace(/-/g, '+').replace(/_/g, '/');
  const padLength = (4 - (padded.length % 4)) % 4;
  const binary = atob(padded + '='.repeat(padLength));
  const buffer = new ArrayBuffer(binary.length);
  const bytes = new Uint8Array(buffer);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

export async function registerPasskey(mfaEnrollmentToken?: string): Promise<string> {
  if (!isWebAuthnSupported()) {
    throw new Error('Passkeys / WebAuthn are not supported in this browser.');
  }
  const options = await authApi.webauthnRegisterOptions(mfaEnrollmentToken);

  const publicKey: PublicKeyCredentialCreationOptions = {
    challenge: base64urlToUint8Array(options.challenge),
    rp: options.rp,
    user: {
      ...options.user,
      id: base64urlToUint8Array(options.user.id),
    },
    pubKeyCredParams: options.pubKeyCredParams,
    timeout: options.timeout,
    attestation: options.attestation,
    authenticatorSelection: options.authenticatorSelection,
    excludeCredentials: (options.excludeCredentials || []).map((cred: any) => ({
      ...cred,
      id: base64urlToUint8Array(cred.id),
    })),
  };

  const credential = (await navigator.credentials.create({
    publicKey,
  })) as PublicKeyCredential | null;
  if (!credential) {
    throw new Error('Passkey creation was cancelled.');
  }

  const attestationResponse = credential.response as AuthenticatorAttestationResponse & {
    getTransports?: () => string[];
  };
  const payload = {
    id: credential.id,
    rawId: bufferToBase64url(credential.rawId),
    type: credential.type,
    response: {
      attestationObject: bufferToBase64url(attestationResponse.attestationObject),
      clientDataJSON: bufferToBase64url(attestationResponse.clientDataJSON),
      transports:
        typeof attestationResponse.getTransports === 'function'
          ? attestationResponse.getTransports()
          : [],
    },
  };

  const res = await authApi.webauthnRegisterVerify(payload, options.challenge, mfaEnrollmentToken);
  return res.message || 'Passkey registered successfully';
}

export async function authenticateWithPasskey(mfaToken: string) {
  if (!isWebAuthnSupported()) {
    throw new Error('Passkeys / WebAuthn are not supported in this browser.');
  }
  const options = await authApi.webauthnLoginOptions(mfaToken);
  const publicKey: PublicKeyCredentialRequestOptions = {
    challenge: base64urlToUint8Array(options.challenge),
    rpId: options.rpId,
    timeout: options.timeout,
    userVerification: options.userVerification,
    allowCredentials: (options.allowCredentials || []).map((cred: any) => ({
      ...cred,
      id: base64urlToUint8Array(cred.id),
    })),
  };

  const assertion = (await navigator.credentials.get({
    publicKey,
  })) as PublicKeyCredential | null;
  if (!assertion) {
    throw new Error('Passkey verification was cancelled.');
  }

  const authResponse = assertion.response as AuthenticatorAssertionResponse;
  const payload = {
    id: assertion.id,
    rawId: bufferToBase64url(assertion.rawId),
    type: assertion.type,
    response: {
      authenticatorData: bufferToBase64url(authResponse.authenticatorData),
      clientDataJSON: bufferToBase64url(authResponse.clientDataJSON),
      signature: bufferToBase64url(authResponse.signature),
      userHandle: authResponse.userHandle ? bufferToBase64url(authResponse.userHandle) : null,
    },
  };

  return authApi.webauthnLoginVerify(mfaToken, payload, options.challenge);
}
