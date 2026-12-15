"""Run from repository root with Python, Playwright and Chromium."""
import json
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

materials, questions = [json.loads(Path(f+'.json').read_text())
                        for f in ('materials', 'questions')]
for items, count, field in [(materials, 164, 'title'), (questions, 314, 'question')]:
    assert len(items) == len({x['id'] for x in items}) == count
    assert len({x[field] for x in items}) == count
    for x in items:
        assert x['source'] and x['checkedAt']
        if x['verification'] not in ('legacy','icf'):
            assert x['sourceUrl'].startswith(('https://laws.e-gov.go.jp/', 'https://www.mhlw.go.jp/'))
assert len({q["category"] for q in questions}) == 15
for q in questions:
    assert q['explanation'] and 0 <= q['answer'] < len(q['choices'])
    assert len(set(q['choices'])) == len(q['choices'])
    if 'materialId' in q:
        assert any(m['id'] == q['materialId'] and m['category'] == q['category'] for m in materials)

old = dict(history=[dict(id='Q001', correct=False)], bookmarks=['INS001'],
           read=['INS002'], review={'Q001': True}, font=20)
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
    for width in [320, 390, 430]:
        page = browser.new_page(viewport=dict(width=width, height=844), is_mobile=True, has_touch=True)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        page.route('https://study.test/**', lambda r: r.fulfill(path=Path(r.request.url.split('?')[0].split('/')[-1])))
        ev = page.evaluate
        def fits():
            assert ev('document.documentElement.scrollWidth <= innerWidth')
        page.goto('https://study.test/index.html')
        page.wait_for_function('activeQuestions().length===314 && activeMaterials().length===164')
        ev('data=>localStorage.setItem(KEY,JSON.stringify(data))', old)
        page.reload()
        page.wait_for_function('questions.length===314')
        assert ev('state') == old
        fits()
        page.fill('input', '初期　加算')
        page.locator('#results details').first.locator('button').first.click()
        fits()
        page.locator('article button').first.click()
        assert len(ev('state.bookmarks')) == 2
        ev('openBookmarks(true)')
        page.locator('article button').nth(1).click()
        assert page.locator('article').count() == 1
        ev("startQuiz('review')")
        page.click('#choice1')
        page.click('#feedback .primary')
        assert ev('reviewItems().length') == 0
        ev("startQuiz('new')")
        ev('answerQuestion((queue[0].answer+1)%2);answerQuestion(0)')
        assert ev('state.history.length===3 && reviewItems().length===1')
        ev('settings()')
        with page.expect_download() as download:
            ev('backup()')
        saved = json.loads(download.value.path().read_text())
        ev('state=defaults()')
        page.locator('input[type=file]').set_input_files(download.value.path())
        page.wait_for_function('state.history.length===3')
        assert ev('state') == saved
        for tab in ('home','text','quiz','review','stats'):
            ev('t=>show(t)', tab)
            fits()
        assert ev('categories.every(([id])=>{openCategory(id);return document.documentElement.scrollWidth<=innerWidth})')
        assert not errors, errors
        page.close()
        print(width, 'OK')
    browser.close()
