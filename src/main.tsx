// Keep OAuth codes out of the workspace router and Supabase authentication.
if (location.pathname === '/auth/hf') {
  const params = new URLSearchParams(location.search);
  const state = params.get('state');
  history.replaceState(null, '', '/auth/hf');
  if (state && /^[a-zA-Z0-9_-]{43}$/.test(state)) {
    const channel = new BroadcastChannel('trustcheck-hf-' + state);
    channel.postMessage({state,code:params.get('code')});
    channel.close();
    window.close();
  }
  document.getElementById('root')!.textContent = 'Return to your original TrustCheck tab to finish sign-in.';
}
else {
  void import('./workspace');
}
