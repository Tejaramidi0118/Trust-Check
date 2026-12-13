// Disabled fallback: never manufacture forensic results when the detector is unavailable.
Deno.serve((request) => {
  const headers = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type", "Content-Type": "application/json"};
  if (request.method === "OPTIONS") return new Response(null, {headers});
  return new Response(JSON.stringify({error: "Experimental media screening is unavailable. No authenticity conclusion was made."}), {status: 503, headers});
});
