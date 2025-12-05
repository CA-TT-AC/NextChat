#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动填写问卷星问卷脚本
"""
import asyncio
from playwright.async_api import async_playwright
import time

async def fill_survey():
    async with async_playwright() as p:
        # 启动浏览器（无头模式）
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()
        
        try:
            print("正在打开问卷页面...")
            await page.goto('https://v.wjx.cn/vm/QeVL4Ww.aspx', wait_until='networkidle', timeout=60000)
            
            # 等待页面加载
            await asyncio.sleep(2)
            
            # 查找并点击"开始作答"按钮
            print("正在查找开始作答按钮...")
            try:
                # 尝试多种可能的选择器
                start_selectors = [
                    '#slideChunk',
                    '.slideChunkWord',
                    'text=开始作答',
                    'div:has-text("开始作答")'
                ]
                
                clicked = False
                for selector in start_selectors:
                    try:
                        element = await page.wait_for_selector(selector, timeout=3000)
                        if element:
                            await element.click()
                            print(f"已点击开始作答按钮 (使用选择器: {selector})")
                            clicked = True
                            break
                    except:
                        continue
                
                if not clicked:
                    print("未找到开始作答按钮，尝试直接点击页面...")
                    await page.click('body')
                
            except Exception as e:
                print(f"点击开始作答时出错: {e}")
            
            # 等待问卷内容加载
            print("等待问卷内容加载...")
            await asyncio.sleep(5)
            
            # 尝试滚动页面以确保所有内容加载
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(2)
            await page.evaluate('window.scrollTo(0, 0)')
            await asyncio.sleep(1)
            
            print("正在分析问卷问题...")
            
            # 获取所有问题文本，用于智能填写
            question_texts = []
            try:
                question_elements = await page.query_selector_all('.field-label, .field-label-top, .field-question, .topic-title')
                for q in question_elements:
                    text = await q.inner_text()
                    if text:
                        question_texts.append(text.strip())
                        print(f"发现问题: {text.strip()[:50]}...")
            except:
                pass
            
            # 填写问卷的逻辑
            print(f"\n开始填写问卷...")
            
            # 1. 填写文本输入框和文本域
            text_inputs = await page.query_selector_all('input[type="text"], textarea, input[type="number"]')
            print(f"找到 {len(text_inputs)} 个文本输入框")
            
            search_keywords = [
                '数据可视化',
                '图表设计',
                'infographic',
                'chart design',
                '数据图表',
                '可视化设计'
            ]
            
            for i, text_input in enumerate(text_inputs):
                try:
                    is_visible = await text_input.is_visible()
                    is_editable = await text_input.is_editable()
                    
                    if is_visible and is_editable:
                        # 获取输入框附近的文本，判断问题类型
                        placeholder = await text_input.get_attribute('placeholder') or ''
                        name = await text_input.get_attribute('name') or ''
                        input_id = await text_input.get_attribute('id') or ''
                        
                        # 查找父元素中的问题文本
                        parent = await text_input.evaluate_handle('el => el.closest(".field, .topic, .question")')
                        question_context = ''
                        if parent:
                            try:
                                question_context = await parent.as_element().inner_text() if hasattr(parent, 'as_element') else ''
                            except:
                                pass
                        
                        # 根据上下文填写答案
                        if any(keyword in (placeholder + name + input_id + question_context).lower() for keyword in ['搜索', 'search', '关键词', 'keyword', '输入']):
                            # 搜索词相关
                            answer = search_keywords[i % len(search_keywords)]
                            await text_input.fill(answer)
                            print(f"  ✓ 填写搜索词: {answer}")
                        elif any(keyword in (placeholder + name + question_context).lower() for keyword in ['年龄', 'age']):
                            await text_input.fill('25')
                            print(f"  ✓ 填写年龄: 25")
                        elif any(keyword in (placeholder + name + question_context).lower() for keyword in ['邮箱', 'email']):
                            await text_input.fill('test@example.com')
                            print(f"  ✓ 填写邮箱")
                        else:
                            # 默认填写合理的答案
                            if 'textarea' in await text_input.evaluate('el => el.tagName.toLowerCase()'):
                                await text_input.fill('这是一个关于数据可视化图表设计的测试回答。')
                            else:
                                await text_input.fill('测试答案')
                            print(f"  ✓ 填写文本输入框 {i+1}")
                        
                        await asyncio.sleep(0.5)
                except Exception as e:
                    print(f"  ✗ 填写文本输入框 {i+1} 时出错: {e}")
            
            # 2. 选择单选按钮（每个问题组选择第一个可见选项）
            radio_inputs = await page.query_selector_all('input[type="radio"]')
            print(f"找到 {len(radio_inputs)} 个单选按钮")
            
            selected_radio_groups = set()
            for radio in radio_inputs:
                try:
                    is_visible = await radio.is_visible()
                    if is_visible:
                        name = await radio.get_attribute('name')
                        if name and name not in selected_radio_groups:
                            await radio.click()
                            selected_radio_groups.add(name)
                            # 获取选项文本
                            try:
                                label = await radio.evaluate_handle('el => el.closest("label")')
                                if label:
                                    option_text = await label.as_element().inner_text() if hasattr(label, 'as_element') else ''
                                    print(f"  ✓ 选择单选: {option_text.strip()[:30]}")
                            except:
                                print(f"  ✓ 选择单选按钮组: {name}")
                            await asyncio.sleep(0.5)
                except Exception as e:
                    print(f"  ✗ 选择单选按钮时出错: {e}")
            
            # 3. 选择复选框（每个问题组选择1-2个选项）
            checkbox_inputs = await page.query_selector_all('input[type="checkbox"]')
            print(f"找到 {len(checkbox_inputs)} 个复选框")
            
            checkbox_groups = {}
            for checkbox in checkbox_inputs:
                try:
                    is_visible = await checkbox.is_visible()
                    if is_visible:
                        name = await checkbox.get_attribute('name') or 'default'
                        if name not in checkbox_groups:
                            checkbox_groups[name] = []
                        checkbox_groups[name].append(checkbox)
                except:
                    pass
            
            # 每个组选择1-2个选项
            for name, checkboxes in checkbox_groups.items():
                select_count = min(2, len(checkboxes))
                for checkbox in checkboxes[:select_count]:
                    try:
                        await checkbox.click()
                        try:
                            label = await checkbox.evaluate_handle('el => el.closest("label")')
                            if label:
                                option_text = await label.as_element().inner_text() if hasattr(label, 'as_element') else ''
                                print(f"  ✓ 选择复选框: {option_text.strip()[:30]}")
                        except:
                            print(f"  ✓ 选择复选框")
                        await asyncio.sleep(0.3)
                    except Exception as e:
                        print(f"  ✗ 选择复选框时出错: {e}")
            
            # 4. 处理下拉选择框
            selects = await page.query_selector_all('select')
            for select in selects:
                try:
                    is_visible = await select.is_visible()
                    if is_visible:
                        options = await select.query_selector_all('option')
                        if len(options) > 1:  # 至少有一个选项（不包括默认的"请选择"）
                            await select.select_option(index=1)  # 选择第二个选项
                            print(f"  ✓ 选择下拉选项")
                            await asyncio.sleep(0.3)
                except Exception as e:
                    print(f"  ✗ 选择下拉框时出错: {e}")
            
            # 等待一下让所有操作完成
            await asyncio.sleep(2)
            
            # 尝试查找并点击提交按钮
            print("\n正在查找提交按钮...")
            
            # 先滚动到底部，确保提交按钮可见
            await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1)
            
            submit_selectors = [
                'button:has-text("提交")',
                'input[type="submit"]',
                'button[type="submit"]',
                '.submit-btn',
                '#submit_button',
                'text=提交',
                'a:has-text("提交")',
                '.submit-button',
                '#submitButton',
                'div.submit',
                'div:has-text("提交")',
                'input[value*="提交"]',
                'input[value*="提交问卷"]',
                'button.submit',
                '.next-button',
                '#next_button'
            ]
            
            submitted = False
            for selector in submit_selectors:
                try:
                    submit_btn = await page.query_selector(selector)
                    if submit_btn:
                        is_visible = await submit_btn.is_visible()
                        if is_visible:
                            # 尝试点击
                            await submit_btn.scroll_into_view_if_needed()
                            await asyncio.sleep(0.5)
                            await submit_btn.click()
                            print(f"已点击提交按钮 (使用选择器: {selector})")
                            submitted = True
                            await asyncio.sleep(3)
                            break
                except Exception as e:
                    continue
            
            # 如果没找到，尝试通过JavaScript直接提交表单
            if not submitted:
                try:
                    result = await page.evaluate('''
                        () => {
                            const form = document.querySelector('form');
                            if (form) {
                                form.submit();
                                return true;
                            }
                            return false;
                        }
                    ''')
                    if result:
                        print("通过JavaScript提交了表单")
                        submitted = True
                        await asyncio.sleep(3)
                except:
                    pass
            
            if not submitted:
                print("未找到提交按钮，尝试查找下一页按钮...")
                # 可能有多页，尝试找"下一页"或"继续"按钮
                next_selectors = [
                    'button:has-text("下一页")',
                    'button:has-text("继续")',
                    'a:has-text("下一页")',
                    '.next-page',
                    '#nextPage'
                ]
                for selector in next_selectors:
                    try:
                        next_btn = await page.query_selector(selector)
                        if next_btn and await next_btn.is_visible():
                            await next_btn.click()
                            print(f"点击了下一页按钮: {selector}")
                            await asyncio.sleep(3)
                            # 递归填写下一页（简化处理，只处理一页）
                            break
                    except:
                        continue
            
            # 检查是否提交成功
            print("等待提交结果...")
            await asyncio.sleep(5)  # 等待更长时间
            
            # 检查是否有验证码
            captcha_elements = await page.query_selector_all('.captcha, #captcha, .verify-code, [class*="captcha"], [id*="captcha"]')
            if captcha_elements:
                print("⚠️  检测到验证码，需要手动处理")
            
            current_url = page.url
            page_content = await page.content()
            page_text = await page.inner_text('body')
            
            # 检查多种成功标识
            success_indicators = [
                'success' in current_url.lower(),
                '完成' in page_text,
                '提交成功' in page_text,
                '感谢' in page_text and '参与' in page_text,
                '问卷已完成' in page_text,
                'success' in page_content.lower()
            ]
            
            if any(success_indicators):
                print("\n✅ 问卷提交成功！")
                print(f"当前URL: {current_url}")
            else:
                print("\n⚠️  问卷填写完成，但提交状态未知")
                print(f"当前URL: {current_url}")
                # 检查页面是否有错误提示
                error_elements = await page.query_selector_all('.error, .warning, [class*="error"], [class*="warning"]')
                if error_elements:
                    for err in error_elements[:3]:
                        try:
                            err_text = await err.inner_text()
                            if err_text:
                                print(f"页面提示: {err_text.strip()[:100]}")
                        except:
                            pass
            
            # 保存页面截图以便查看
            try:
                await page.screenshot(path='/workspace/survey_result.png', full_page=True)
                print("已保存页面截图到 survey_result.png")
            except:
                pass
            
        except Exception as e:
            print(f"发生错误: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            await browser.close()

if __name__ == '__main__':
    asyncio.run(fill_survey())
