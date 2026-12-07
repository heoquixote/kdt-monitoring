"""고용24 Open API 호출 공통부. www가 막히면 m 도메인으로 넘어간다.

2026-12-04부터 www.work24.go.kr이 GitHub Actions 러너(해외 IP)에서 TCP 연결 시간 초과로 막혔다.
같은 경로·같은 인증키로 m.work24.go.kr은 정상 응답하므로, 연결 단계 실패(ConnectError·ConnectTimeout)에만
다음 호스트로 넘어가고 한 번 성공한 호스트를 그 실행 동안 계속 쓴다. HTTP 오류·읽기 시간 초과는 그대로 올린다.
"""
import httpx

HOSTS = ["https://www.work24.go.kr", "https://m.work24.go.kr"]
PATH = "/cm/openApi/call/hr/{svc}.do"
CONNECT_TIMEOUT = 10

_ok_host: str | None = None


def url(svc: str, host: str = HOSTS[0]) -> str:
    return host + PATH.format(svc=svc)


def get(client: httpx.Client, svc: str, params: dict, timeout: float = 30) -> httpx.Response:
    """svc 예: 'callOpenApiSvcInfo310L01'. 성공 호스트를 기억해 다음 호출부터 바로 쓴다."""
    global _ok_host
    hosts = [_ok_host] if _ok_host else HOSTS
    last = None
    for host in hosts:
        try:
            r = client.get(url(svc, host), params=params,
                           timeout=httpx.Timeout(timeout, connect=CONNECT_TIMEOUT))
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            last = e
            print(f"[work24] {host} 연결 실패({type(e).__name__}), 다음 호스트 시도")
            continue
        if _ok_host != host:
            print(f"[work24] {host} 사용")
        _ok_host = host
        r.raise_for_status()
        return r
    raise last
