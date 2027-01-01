import { connection } from 'next/server';
import { associationResponse } from '@/lib/app-associations';

export async function GET() {
  await connection();
  return associationResponse('android');
}
