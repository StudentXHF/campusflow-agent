import { http } from '@kit.NetworkKit';
import { ActionItem } from '../models/ActionModels';

export class CampusFlowApi {
  private readonly baseUrl: string;

  constructor(baseUrl: string = 'http://127.0.0.1:8000') {
    this.baseUrl = baseUrl;
  }

  async capture(content: string, source: string = 'harmony-app'): Promise<ActionItem> {
    const request = http.createHttp();
    try {
      const response = await request.request(`${this.baseUrl}/api/v1/captures`, {
        method: http.RequestMethod.POST,
        header: { 'Content-Type': 'application/json' },
        extraData: JSON.stringify({ content, source }),
        connectTimeout: 10_000,
        readTimeout: 20_000
      });
      if (response.responseCode !== 201) {
        throw new Error(`Agent service returned ${response.responseCode}`);
      }
      return JSON.parse(response.result.toString()) as ActionItem;
    } finally {
      request.destroy();
    }
  }
}

