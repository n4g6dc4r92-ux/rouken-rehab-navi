"""Validate the installable app on a loopback origin, then disconnect it."""
import shutil
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
    ctx = browser.new_context(viewport=dict(width=375, height=812), is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    url = f'http://127.0.0.1:{server.server_port}/'
    page.goto(url+'?release=1')
    page.wait_for_function('navigator.serviceWorker.controller && materials.length===164')
    ctx.set_offline(True)
    page.reload()
    page.wait_for_function('questions.length===314')
    ev = page.evaluate
    assert ev("days.length===30 && days.every((d,i)=>lesson(i).length===d.length-1 && lesson(i).every(m=>questions.some(q=>q.materialId===m.id)))")
    ev('course(0)')
    for button in page.locator('article button:last-child').all():
        button.click()
    assert ev('finished(0)')
    ev("startQuiz('lesson',0)")
    assert ev('queue.length && queue.every(q=>lesson(0).some(m=>m.id===q.materialId))')
    ev("startQuiz('exam')")
    assert ev('queue.length===30 && categories.every(([c])=>queue.filter(q=>q.category===c).length===2)')
    ev('answerQuestion((queue[0].answer+1)%queue[0].choices.length)')
    assert not page.locator('#feedback').inner_text()
    ev('for(let i=1;i<30;i++)answerQuestion(queue[i].answer)')
    assert '29 / 30' in page.locator('.hero').inner_text()
    assert ev('state.history.length===30 && reviewItems().length===1 && streak()===1')
    ev("show('stats')")
    assert page.locator('.month .today small').inner_text() == '30'
    page.click('[aria-label="前月"]')
    assert not page.locator('.month .today').count()
    ev("startQuiz('weak',reviewItems()[0].category)")
    assert ev("queue.length===1 && queue[0].id===reviewItems()[0].id")
    ev("answerQuestion(queue[0].answer);nextQuestion(true)")
    page.reload()
    page.wait_for_function('questions.length===314')
    assert ev('finished(0) && state.history.length===31 && !reviewItems().length')
    assert ev("""questions.every(q=>{
        queue=[q];exam=false;position=0;renderQuestion();
        return document.querySelectorAll('.card .choice').length===q.choices.length &&
          document.documentElement.scrollWidth<=innerWidth;
    })""")
    assert ev('navigator.onLine===false')
    assert not errors, errors
    browser.close()
    server.shutdown()
    print('Offline reload, course, exam, calendar, review and 314 question layouts OK')
