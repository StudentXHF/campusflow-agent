import { http } from '@kit.NetworkKit';
import { ActionItem } from '../models/ActionModels';

interface CapturePayload {
  content: string;
  source: string;
}

interface ClarifyPayload {
  due_at: string;
}

export class CampusFlowApi {
  private readonly baseUrl: string;

  constructor(baseUrl: string = 'http://127.0.0.1:8000') {
    this.baseUrl = baseUrl;
  }

  private async requestJson(
    path: string,
    method: http.RequestMethod,
    data?: string
  ): Promise<object> {
    const request = http.createHttp();
    try {
      const options: http.HttpRequestOptions = {
        method,
        extraData: data,
        connectTimeout: 10_000,
        readTimeout: 20_000
      };
      const response = await request.request(`${this.baseUrl}${path}`, options);
      if (response.responseCode < 200 || response.responseCode >= 300) {
        throw new Error(`Agent service returned ${response.responseCode}`);
      }
      return JSON.parse(response.result.toString()) as object;
    } catch (_) {
      throw new Error('Network request failed. Please check the agent service connection.');
    } finally {
      request.destroy();
    }
  }

  async capture(content: string, source: string = 'harmony-app'): Promise<ActionItem> {
    const payload: CapturePayload = {
      content,
      source
    };
    return await this.requestJson('/api/v1/captures', http.RequestMethod.POST,
      JSON.stringify(payload)) as ActionItem;
  }

  async listActions(): Promise<ActionItem[]> {
    return await this.requestJson('/api/v1/actions', http.RequestMethod.GET) as ActionItem[];
  }

  async clarify(actionId: string, dueAt: string): Promise<ActionItem> {
    const payload: ClarifyPayload = { due_at: dueAt };
    return await this.requestJson(
      `/api/v1/actions/${encodeURIComponent(actionId)}/clarify`,
      http.RequestMethod.POST,
      JSON.stringify(payload)
    ) as ActionItem;
  }

  async confirm(actionId: string): Promise<ActionItem> {
    return await this.requestJson(
      `/api/v1/actions/${encodeURIComponent(actionId)}/confirm`,
      http.RequestMethod.POST
    ) as ActionItem;
  }

  async complete(actionId: string): Promise<ActionItem> {
    return await this.requestJson(
      `/api/v1/actions/${encodeURIComponent(actionId)}/complete`,
      http.RequestMethod.POST
    ) as ActionItem;
  }

  async dismiss(actionId: string): Promise<ActionItem> {
    return await this.requestJson(
      `/api/v1/actions/${encodeURIComponent(actionId)}/dismiss`,
      http.RequestMethod.POST
    ) as ActionItem;
  }
}
