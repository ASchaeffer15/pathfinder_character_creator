import os
import sys
import tempfile
sys.stdout.reconfigure(encoding='utf-8')

from fastapi.testclient import TestClient
from backend import feat_excel_service
from backend.knowledge_service import knowledge_service
from backend.model_service import model_service
from backend.database_service import character_vault
from backend.api import app


def run_tests():
    # Isolate test persistence to a temp directory so live data/ files are never mutated
    orig_custom_file = feat_excel_service.CUSTOM_FEATS_FILE
    orig_template_path = feat_excel_service.TEMPLATE_PATH
    orig_knowledge_file = knowledge_service.store_file
    orig_docs = list(knowledge_service.documents)
    orig_chunks = list(knowledge_service.chunks)
    orig_hf_token_path = model_service.hf_token_path
    orig_hf_token = model_service._hf_token
    orig_hf_username = model_service._hf_username
    orig_hf_source = model_service._hf_token_source
    orig_hf_env = os.environ.get("HF_TOKEN")
    orig_compute_path = model_service.compute_config_path
    orig_compute_pref = model_service.compute_preference
    orig_cuda_hw = model_service.cuda_hardware_available
    orig_gpu_hw_name = model_service.gpu_hardware_name
    orig_cuda_avail = model_service.cuda_available
    orig_device_name = model_service.device_name
    orig_vault_url = character_vault.database_url
    orig_vault_sqlite = character_vault.sqlite_path
    orig_vault_init = character_vault._initialized

    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            feat_excel_service.CUSTOM_FEATS_FILE = os.path.join(tmpdir, "custom_feats.json")
            feat_excel_service.TEMPLATE_PATH = os.path.join(tmpdir, "Pathfinder_2e_Feats_Template.xlsx")
            knowledge_service.store_file = os.path.join(tmpdir, "knowledge_vectors.json")
            model_service.hf_token_path = os.path.join(tmpdir, "hf_token.json")
            model_service.compute_config_path = os.path.join(tmpdir, "compute_config.json")
            character_vault.database_url = None
            character_vault.sqlite_path = os.path.join(tmpdir, "test_characters.db")
            character_vault._initialized = False
            model_service._hf_token = None
            model_service._hf_username = None
            model_service._hf_token_source = None
            os.environ.pop("HF_TOKEN", None)
            feat_excel_service.generate_feat_template_excel(feat_excel_service.TEMPLATE_PATH)

            client = TestClient(app)

            # 1. Health & Model Status
            health = client.get('/api/health')
            assert health.status_code == 200 and health.json()['status'] == 'ok'

            status = client.get('/api/model/status')
            assert status.status_code == 200
            status_json = status.json()
            assert 'storage_dir' in status_json
            assert 'load_progress' in status_json
            assert status_json['load_progress']['stage'] in ('idle', 'verifying', 'downloading', 'initializing', 'ready', 'error')
            assert isinstance(status_json['load_progress']['percent'], int)

            # 2. Template Download
            res = client.get('/api/feats/template')
            assert res.status_code == 200 and len(res.content) > 1000
            print('GET /api/feats/template status:', res.status_code, 'Content length:', len(res.content))

            # 3. Invalid extension rejection
            bad_res = client.post('/api/feats/upload-excel', files={'file': ('bad.txt', b'hello', 'text/plain')})
            assert bad_res.status_code == 400

            # 4. Valid Excel Upload
            with open(feat_excel_service.TEMPLATE_PATH, 'rb') as f:
                upload_res = client.post(
                    '/api/feats/upload-excel',
                    files={'file': ('Pathfinder_2e_Feats_Template.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
                )
            assert upload_res.status_code == 200, upload_res.text
            payload = upload_res.json()
            assert payload['success'] is True and payload['imported_count'] == 5

            list_res = client.get('/api/feats/custom')
            assert list_res.status_code == 200 and len(list_res.json()['feats']) == 5
            print('GET /api/feats/custom count:', len(list_res.json()['feats']))

            # 5. Character build alias endpoint (/api/character/build and /api/character/generate)
            for route in ('/api/character/generate', '/api/character/build'):
                b_res = client.post(route, json={'level': 5, 'class_name': 'Wizard', 'ancestry_name': 'Elf'})
                assert b_res.status_code == 200, f"{route} failed: {b_res.text}"
                assert b_res.json()['class'] == 'Wizard' and b_res.json()['level'] == 5

            # 6. Tactical Advisor uses actual Intimidation modifier (not hardcoded +4)
            t_res = client.post('/api/tactics/advise', json={
                'scenario': 'Solo boss ogre ahead',
                'character_context': {
                    'name': 'Valeros', 'class': 'Fighter', 'level': 10, 'ac': 30,
                    'currentHp': 150, 'maxHp': 150, 'speed': 30,
                    'abilities': {'charisma': {'score': 16, 'modifier': 3}},
                    'skillsProf': {'intimidation': 'M'},
                    'feats': [{'name': 'Sudden Charge'}],
                    'strikes': [{'name': 'Longsword', 'attackBonus': 21, 'damageFormula': '2d8+6 S', 'traits': []}]
                }
            })
            assert t_res.status_code == 200
            demoralize_action = next(a for a in t_res.json()['executable_actions'] if a['id'] == 'roll-demoralize')
            assert demoralize_action['bonus'] == 19, f"Expected Intimidation +19 (3 + 10 + 6), got {demoralize_action}"

            # 7. Security headers & path traversal protection
            assert health.headers.get('x-content-type-options') == 'nosniff'
            assert health.headers.get('x-frame-options') == 'DENY'
            assert health.headers.get('referrer-policy') == 'no-referrer'

            trav = client.get('/../../requirements.txt')
            assert trav.status_code in (400, 403, 404) or 'fastapi' not in trav.text.lower()

            # 8. Model load repo_id / gguf_filename validation
            bad_repo = client.post('/api/model/load', json={'repo_id': 'https://evil.example/foo/bar', 'gguf_filename': 'model.gguf'})
            assert bad_repo.status_code == 400
            bad_file = client.post('/api/model/load', json={'repo_id': 'owner/repo', 'gguf_filename': '../secret.gguf'})
            assert bad_file.status_code == 400

            # 9. Chat RAG & dict-safe character_context
            chat_res = client.post('/api/chat', json={
                'message': 'How does Shield Block work?',
                'use_rag': True,
                'character_context': {
                    'name': 'Valeros', 'level': 5, 'class': 'Fighter', 'ancestry': 'Human',
                    'feats': [{'name': 'Shield Block'}],
                    'strikes': [{'name': 'Longsword'}]
                }
            })
            assert chat_res.status_code == 200
            assert 'Hardness' in chat_res.json()['reply']

            # 10. Chat must NOT default to a character when character_context is None
            no_char = client.post('/api/chat', json={'message': 'Hello!', 'character_context': None})
            assert no_char.status_code == 200
            no_char_reply = no_char.json()['reply']
            assert 'Fighter' not in no_char_reply and 'Valeros' not in no_char_reply, no_char_reply

            # 11. Chat must strictly reflect ONLY the character displayed on screen (no hijacking into new Fighter build)
            on_screen = client.post('/api/chat', json={
                'message': 'Review my current character on screen',
                'character_context': {
                    'name': 'Kitsune Tinker', 'level': 7, 'ancestry': 'Kitsune',
                    'heritage': 'Empty Sky Kitsune', 'class': 'Inventor',
                    'background': 'Tinker', 'ac': 25, 'currentHp': 82, 'maxHp': 82,
                    'feats': [{'name': 'Overdrive'}],
                    'strikes': [{'name': 'Bow Staff', 'attackBonus': 16, 'damageFormula': '2d6+4 P', 'traits': []}]
                }
            })
            assert on_screen.status_code == 200
            on_screen_data = on_screen.json()
            assert 'Kitsune Tinker' in on_screen_data['reply'] and 'Inventor' in on_screen_data['reply'], on_screen_data['reply']
            assert on_screen_data.get('suggested_action') is None, on_screen_data

            # 12. Hugging Face Access Token endpoints (validation, masked status, never leaks raw token, disconnect)
            bad_tok = client.post('/api/model/hf-token', json={'token': 'not_a_hf_token', 'verify': False})
            assert bad_tok.status_code == 400, bad_tok.text

            secret_tok = 'hf_testtoken12345678'
            save_tok = client.post('/api/model/hf-token', json={'token': secret_tok, 'verify': False})
            assert save_tok.status_code == 200, save_tok.text
            save_data = save_tok.json()
            assert save_data['hf_token_configured'] is True
            assert save_data['hf_token_masked'] == 'hf_••••5678'
            assert secret_tok not in save_tok.text

            get_tok = client.get('/api/model/hf-token')
            assert get_tok.status_code == 200
            assert get_tok.json()['hf_token_configured'] is True
            assert secret_tok not in get_tok.text

            status_after = client.get('/api/model/status')
            assert status_after.status_code == 200
            assert status_after.json()['hf_token_configured'] is True
            assert status_after.json()['hf_token_masked'] == 'hf_••••5678'
            assert secret_tok not in status_after.text

            del_tok = client.delete('/api/model/hf-token')
            assert del_tok.status_code == 200
            assert del_tok.json()['hf_token_configured'] is False
            assert not os.path.exists(model_service.hf_token_path)

            # 13. CPU / GPU compute mode toggle endpoint
            bad_mode = client.post('/api/model/compute-mode', json={'mode': 'tpu'})
            assert bad_mode.status_code == 400

            cpu_mode = client.post('/api/model/compute-mode', json={'mode': 'cpu'})
            assert cpu_mode.status_code == 200, cpu_mode.text
            assert cpu_mode.json()['compute_mode'] == 'cpu'
            assert cpu_mode.json()['system_status']['cuda_available'] is False

            if not model_service.cuda_hardware_available:
                no_gpu = client.post('/api/model/compute-mode', json={'mode': 'gpu'})
                assert no_gpu.status_code == 400

            # 14. Verify loaded local LLM is actually invoked by /api/chat (not bypassed by rules engine)
            class _FakeLlama:
                def create_completion(self, prompt, max_tokens=450, temperature=0.7, stop=None):
                    return {"choices": [{"text": "Llama GPU response: flanking gives Off-Guard (-2 AC)."}]}

            orig_model_inst = model_service.active_model_instance
            orig_loaded_gguf = model_service.loaded_gguf_file
            try:
                model_service.active_model_instance = _FakeLlama()
                model_service.loaded_gguf_file = "Llama-3.2-3B-Instruct-Q4_K_M.gguf"
                llm_chat = client.post('/api/chat', json={
                    'message': 'How does flanking help my melee attacks?',
                    'use_rag': False,
                    'character_context': None
                })
                assert llm_chat.status_code == 200, llm_chat.text
                llm_data = llm_chat.json()
                assert 'Llama GPU response' in llm_data['reply'], llm_data
                assert 'Local LLM' in llm_data['model_source'], llm_data
            finally:
                model_service.active_model_instance = orig_model_inst
                model_service.loaded_gguf_file = orig_loaded_gguf

            # 15. Authentication & Per-User Character Vault (strict max 3 characters per user + isolation)
            anon_me = client.get('/api/auth/me')
            assert anon_me.status_code == 200 and anon_me.json()['authenticated'] is False
            assert client.get('/api/characters').status_code == 401

            # Register User A
            reg_a = client.post('/api/auth/register', json={
                'email': 'playerA@example.com',
                'password': 'StrongPassword123',
                'display_name': 'Player A'
            })
            assert reg_a.status_code == 200, reg_a.text
            assert reg_a.json()['authenticated'] is True
            assert reg_a.json()['max_characters'] == 3

            # Duplicate email rejected (409)
            dup = client.post('/api/auth/register', json={
                'email': 'PLAYERA@example.com',
                'password': 'StrongPassword123',
            })
            assert dup.status_code == 409

            # Save 3 characters (slots 1, 2, 3)
            created_ids = []
            for idx in range(1, 4):
                c_res = client.post('/api/characters', json={
                    'character_data': {
                        'name': f'Hero {idx}',
                        'level': idx * 3,
                        'ancestry': 'Elf',
                        'class': 'Wizard'
                    }
                })
                assert c_res.status_code == 201, c_res.text
                assert c_res.json()['count'] == idx
                created_ids.append(c_res.json()['character']['id'])

            # 4th character MUST be rejected with 409 Conflict (max 3 enforced!)
            fourth = client.post('/api/characters', json={
                'character_data': {'name': 'Hero 4', 'level': 10, 'ancestry': 'Dwarf', 'class': 'Fighter'}
            })
            assert fourth.status_code == 409, fourth.text

            # Updating an existing slot still succeeds even when at 3/3
            upd = client.put(f'/api/characters/{created_ids[0]}', json={
                'character_data': {'name': 'Hero 1 Ascended', 'level': 15, 'ancestry': 'Elf', 'class': 'Wizard'}
            })
            assert upd.status_code == 200 and upd.json()['character']['name'] == 'Hero 1 Ascended'

            # Logout revokes session
            out = client.post('/api/auth/logout')
            assert out.status_code == 200
            assert client.get('/api/characters').status_code == 401

            # User B isolation: cannot touch User A's characters, gets own 3 slots
            client_b = TestClient(app)
            reg_b = client_b.post('/api/auth/register', json={
                'email': 'playerB@example.com',
                'password': 'AnotherPassword99',
                'display_name': 'Player B'
            })
            assert reg_b.status_code == 200
            assert client_b.get('/api/characters').json()['count'] == 0
            assert client_b.delete(f'/api/characters/{created_ids[0]}').status_code == 404
            assert client_b.put(f'/api/characters/{created_ids[0]}', json={'character_data': {'name': 'Hacked'}}).status_code == 404

            # User A logs back in, deletes slot 3, and can now save a new 3rd character
            bad_login = client.post('/api/auth/login', json={'email': 'playerA@example.com', 'password': 'WrongPassword'})
            assert bad_login.status_code == 401
            ok_login = client.post('/api/auth/login', json={'email': 'playerA@example.com', 'password': 'StrongPassword123'})
            assert ok_login.status_code == 200 and ok_login.json()['character_count'] == 3

            del_c = client.delete(f'/api/characters/{created_ids[2]}')
            assert del_c.status_code == 200 and del_c.json()['count'] == 2

            recreate = client.post('/api/characters', json={
                'character_data': {'name': 'Hero 4 Allowed', 'level': 10, 'ancestry': 'Dwarf', 'class': 'Fighter'}
            })
            assert recreate.status_code == 201 and recreate.json()['count'] == 3

            # 16. External OpenAI-compatible LLM API support (never leaks LLM_API_KEY in /api/model/status)
            import httpx
            orig_ext_url = os.environ.get("LLM_API_BASE_URL")
            orig_ext_key = os.environ.get("LLM_API_KEY")
            orig_ext_model = os.environ.get("LLM_API_MODEL")
            orig_httpx_post = httpx.post

            class _FakeExtResp:
                def raise_for_status(self):
                    return None
                def json(self):
                    return {"choices": [{"message": {"content": "External Groq response: Demoralize inflicts Frightened 1."}}]}

            try:
                os.environ["LLM_API_BASE_URL"] = "https://api.groq.com/openai/v1"
                os.environ["LLM_API_KEY"] = "gsk_super_secret_test_key_999"
                os.environ["LLM_API_MODEL"] = "llama-3.3-70b-versatile"
                httpx.post = lambda *a, **kw: _FakeExtResp()

                st_ext = client.get('/api/model/status')
                assert st_ext.status_code == 200
                assert st_ext.json()['external_llm_configured'] is True
                assert st_ext.json()['external_llm_model'] == 'llama-3.3-70b-versatile'
                assert 'gsk_super_secret_test_key_999' not in st_ext.text

                ext_chat = client.post('/api/chat', json={
                    'message': 'How useful is Demoralize?',
                    'use_rag': False,
                    'character_context': None
                })
                assert ext_chat.status_code == 200, ext_chat.text
                assert 'External Groq response' in ext_chat.json()['reply']
                assert 'External LLM (llama-3.3-70b-versatile)' == ext_chat.json()['model_source']
            finally:
                httpx.post = orig_httpx_post
                for k, v in (("LLM_API_BASE_URL", orig_ext_url), ("LLM_API_KEY", orig_ext_key), ("LLM_API_MODEL", orig_ext_model)):
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

            print("[+] All API & security assertions PASSED!")
        finally:
            feat_excel_service.CUSTOM_FEATS_FILE = orig_custom_file
            feat_excel_service.TEMPLATE_PATH = orig_template_path
            knowledge_service.store_file = orig_knowledge_file
            knowledge_service.documents = orig_docs
            knowledge_service.chunks = orig_chunks
            model_service.hf_token_path = orig_hf_token_path
            model_service._hf_token = orig_hf_token
            model_service._hf_username = orig_hf_username
            model_service._hf_token_source = orig_hf_source
            model_service.compute_config_path = orig_compute_path
            model_service.compute_preference = orig_compute_pref
            model_service.cuda_hardware_available = orig_cuda_hw
            model_service.gpu_hardware_name = orig_gpu_hw_name
            model_service.cuda_available = orig_cuda_avail
            model_service.device_name = orig_device_name
            character_vault.database_url = orig_vault_url
            character_vault.sqlite_path = orig_vault_sqlite
            character_vault._initialized = orig_vault_init
            if orig_hf_env is None:
                os.environ.pop("HF_TOKEN", None)
            else:
                os.environ["HF_TOKEN"] = orig_hf_env


if __name__ == "__main__":
    run_tests()
