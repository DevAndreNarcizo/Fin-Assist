// function: ml-predict
import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2'

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

serve(async (req) => {
  // Handle CORS
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const { action, payload, user_id } = await req.json()
    
    // Configura cliente supabase
    const supabaseClient = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_ANON_KEY') ?? '',
      { global: { headers: { Authorization: req.headers.get('Authorization')! } } }
    )

    // A lógica real de ML complexo (treinamento) é melhor feita em Python (Backend/Cloud Run)
    // Edge Functions são JS/Deno. Aqui implementaremos lógica simples ou chamada para API externa
    // Para este MVP, simularemos a inferência simples ou usaremos regras baseadas em dados
    
    let result = {}

    if (action === 'suggest_category') {
        // Exemplo simples de categorização server-side baseada em palavras-chave (se não houver modelo Python rodando)
       const desc = (payload.description || '').toLowerCase()
       if (desc.includes('uber') || desc.includes('99')) result = { category: 'Transporte', confidence: 0.9 }
       else if (desc.includes('ifood') || desc.includes('mercado')) result = { category: 'Alimentação', confidence: 0.85 }
       else result = { category: 'Outros', confidence: 0.1 }
    }
    
    return new Response(JSON.stringify(result), {
      headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      status: 200,
    })

  } catch (error) {
    return new Response(JSON.stringify({ error: error.message }), {
      headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      status: 400,
    })
  }
})
