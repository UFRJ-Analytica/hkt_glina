import type { Metadata } from 'next';
import MarketWorkspace from '../../src/market-workspace';

export const metadata: Metadata = {
  title: 'Jurisdição C & Mercado 09',
  description:
    'Nível Difícil: cadastro declarativo de nova jurisdição sem reprogramar e integração de saída com o mercado de câmbio tokenizado (Desafio 09).',
};

export default function MarketPage() {
  return <MarketWorkspace />;
}
