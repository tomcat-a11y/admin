#!/usr/bin/env python
# -*- coding:utf-8 -*-

import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.append(BASE_DIR)

import time
import yaml
from libs import torndb
import db
import json
from datetime import date, datetime, timedelta

# print __file__
st = os.popen('ps -ef | grep "'+__file__+'" | grep -v "grep" | wc -l' ).read().strip('\n').strip()
if int(st)>2: # 允许进程数
    # exit('process Max No.:%s' %st)
    exit()

print ("[%s]=process:%s=" %(time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(time.time())), st))

SETTINGS_FILE = BASE_DIR + "/settings.yaml"

# MySQL数据库连接配置
try:
    config = yaml.load(open(SETTINGS_FILE, 'r'),Loader=yaml.FullLoader)
except yaml.YAMLError as e:
    print ("Error in configuration file: %s" % e)
    exit()

db.mysql = torndb.Connection(**config['db']['gptmysql'])

def get_or_create_author(author):
    exists = db.mysql.get("SELECT * FROM t_openai_author where user_id = %s", author['user_id'])
    if exists:
        return exists['id']
    else:
        user_id = author['user_id']
        display_name = author['display_name'] if author['display_name'] else ''
        link_to = author['link_to'] if author['link_to'] else ''
        is_verified = 1 if author['is_verified'] else 0
        selected_display = author['selected_display']
        will_receive_support_emails = 1 if 'will_receive_support_emails' in author and author['will_receive_support_emails'] else 0
        display_socials = str(author['display_socials']) if 'display_socials' in author else ''
        return db.mysql.execute("INSERT INTO t_openai_author (user_id, display_name, link_to, is_verified, selected_display, will_receive_support_emails, display_socials, created_on, modified_on) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)", user_id, display_name, link_to, is_verified, selected_display, will_receive_support_emails, display_socials, int(time.time()), int(time.time()))

def get_or_create_tool(tool):
    exists = db.mysql.get("SELECT * FROM t_openai_tool where tool_id = %s", tool['id'])
    if exists:
        return exists['id']
    else:
        tool_id = tool['id']
        tool_type = tool['type']
        # settings = json.dumps(tool['settings']) if tool['settings'] else ''
        # metadata = json.dumps(tool['metadata']) if tool['metadata'] else ''
        return db.mysql.execute("INSERT INTO t_openai_tool (tool_id, type, settings, metadata, created_on, modified_on) VALUES(%s, %s, %s, %s, %s, %s)", tool_id, tool_type, '', '', int(time.time()), int(time.time()))


def get_or_create_file(file):
    exists = db.mysql.get("SELECT * FROM t_openai_file WHERE file_id = %s", file['id'])
    if exists:
        return exists['id']
    else:
        file_id = file['id']
        file_type = file['type']
        file_file_id = file['file_id'] if 'file_id' in file and file['file_id'] else ''
        location = file['location'] if 'location' in file and file['location'] else ''
        return db.mysql.execute("INSERT INTO t_openai_file (file_id, file_type, file_file_id, location, created_on, modified_on) VALUE(%s, %s, %s, %s, %s, %s)", file_id, file_type, file_file_id, location, int(time.time()), int(time.time()))

def get_or_create_filetype(filetype):
    exists = db.mysql.get("SELECT * FROM t_openai_filetype where filetype = %s", filetype)
    if exists:
        return exists['id']
    else:
        return db.mysql.execute("INSERT INTO t_openai_filetype (filetype, created_on, modified_on) VALUE(%s, %s, %s)", filetype, int(time.time()), int(time.time()))


def get_or_create_category(category):
    exists = db.mysql.get("SELECT * FROM t_openai_category where category = %s", category)
    if exists:
        return exists['id']
    else:
        return db.mysql.execute("INSERT INTO t_openai_category (category, created_on, modified_on) VALUE(%s, %s, %s)", category, int(time.time()), int(time.time()))


def get_or_create_tag(tag):
    exists = db.mysql.get("SELECT * FROM t_openai_tag where tag = %s", tag)
    if exists:
        return exists['id']
    else:
        return db.mysql.execute("INSERT INTO t_openai_tag (tag, created_on, modified_on) VALUE(%s, %s, %s)", tag, int(time.time()), int(time.time()))

def get_gpts_by_gizmo_id(gizmo_id):
    return db.mysql.get("SELECT * FROM t_openai_gpts where gizmo_id = %s LIMIT 1", gizmo_id)

def update_gpts(id, params):
    db.mysql.execute("UPDATE t_openai_gpts SET modified_on=%s, created_at=%s, updated_at=%s, expanded_url=%s, exact_url=%s, last_fetched_info_at=%s, openai_tool_ids=%s, product_feature_attachment_type=%s, accepted_mime_type_openai_filetype_ids=%s, image_mime_type_openai_filetype_ids=%s, can_accept_all_mime_type=%s, openai_file_ids=%s, gizmo_id=%s, gizmo_organization_id=%s, gizmo_short_url=%s, openai_author_id=%s, voice=%s, workspace_id=%s, model=%s, instructions=%s, settings=%s, display_name=%s, display_description=%s, prompt_starters=%s, profile_pic_id=%s, profile_picture_url=%s, openai_category_ids=%s, share_recipient=%s, display_created_at=%s, display_updated_at=%s, last_interacted_at=%s, num_interactions=%s, openai_tag_ids=%s, version=%s, live_version=%s, training_disabled=%s, sharing_targets=%s, appeal_info=%s, vanity_metrics_num_conversations=%s, vanity_metrics_num_conversations_str=%s, vanity_metrics_num_pins=%s, vanity_metrics_created_ago_str=%s, vanity_metrics_review_stats_total=%s, vanity_metrics_review_stats_count=%s, workspace_approval_date=%s, workspace_approved=%s, sharing=%s WHERE id = %s", int(time.time()), params['created_at'], params['updated_at'], params['expanded_url'], params['exact_url'], params['last_fetched_info_at'], params['openai_tool_ids'], params['product_feature_attachment_type'], params['accepted_mime_type_openai_filetype_ids'], params['image_mime_type_openai_filetype_ids'], params['can_accept_all_mime_type'], params['openai_file_ids'], params['gizmo_id'],params['gizmo_organization_id'], params['gizmo_short_url'], params['openai_author_id'], params['voice'], params['workspace_id'], params['model'], params['instructions'], params['settings'], params['display_name'], params['display_description'], params['prompt_starters'], params['profile_pic_id'], params['profile_picture_url'], params['openai_category_ids'], params['share_recipient'], params['display_created_at'], params['display_updated_at'], params['last_interacted_at'], params['num_interactions'], params['openai_tag_ids'], params['version'], params['live_version'], params['training_disabled'], params['sharing_targets'], params['appeal_info'], params['vanity_metrics_num_conversations'], params['vanity_metrics_num_conversations_str'], params['vanity_metrics_num_pins'], params['vanity_metrics_created_ago_str'], params['vanity_metrics_review_stats_total'], params['vanity_metrics_review_stats_count'], params['workspace_approval_date'], params['workspace_approved'], params['sharing'], id)


def create_gpts(params):
    db.mysql.execute("INSERT INTO t_openai_gpts (created_on, modified_on, created_at, updated_at, expanded_url, exact_url, last_fetched_info_at, openai_tool_ids, product_feature_attachment_type, accepted_mime_type_openai_filetype_ids, image_mime_type_openai_filetype_ids, can_accept_all_mime_type, openai_file_ids, gizmo_id, gizmo_organization_id, gizmo_short_url, openai_author_id, voice, workspace_id, model, instructions, settings, display_name, display_description, prompt_starters, profile_pic_id, profile_picture_url, openai_category_ids, share_recipient, display_created_at, display_updated_at, last_interacted_at, num_interactions, openai_tag_ids, version, live_version, training_disabled, sharing_targets, appeal_info, vanity_metrics_num_conversations, vanity_metrics_num_conversations_str, vanity_metrics_num_pins, vanity_metrics_created_ago_str, vanity_metrics_review_stats_total, vanity_metrics_review_stats_count, workspace_approval_date, workspace_approved, sharing, blob_img_url) VALUE(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", int(time.time()), int(time.time()), params['created_at'], params['updated_at'], params['expanded_url'], params['exact_url'], params['last_fetched_info_at'], params['openai_tool_ids'], params['product_feature_attachment_type'], params['accepted_mime_type_openai_filetype_ids'], params['image_mime_type_openai_filetype_ids'], params['can_accept_all_mime_type'], params['openai_file_ids'], params['gizmo_id'], params['gizmo_organization_id'], params['gizmo_short_url'], params['openai_author_id'], params['voice'], params['workspace_id'], params['model'], params['instructions'], params['settings'], params['display_name'], params['display_description'], params['prompt_starters'], params['profile_pic_id'], params['profile_picture_url'], params['openai_category_ids'], params['share_recipient'], params['display_created_at'], params['display_updated_at'], params['last_interacted_at'], params['num_interactions'], params['openai_tag_ids'], params['version'], params['live_version'], params['training_disabled'], params['sharing_targets'], params['appeal_info'], params['vanity_metrics_num_conversations'], params['vanity_metrics_num_conversations_str'], params['vanity_metrics_num_pins'], params['vanity_metrics_created_ago_str'], params['vanity_metrics_review_stats_total'], params['vanity_metrics_review_stats_count'], params['workspace_approval_date'], params['workspace_approved'], params['sharing'], '')

def main():
    with open('data.json', 'r', encoding='utf-8') as file:
        data = file.read()
    parsed_data = json.loads(data)
    for item in parsed_data:
        params = {}
        jdata = item['data']
        gizmo_id = jdata['gizmo']['id']
        params['gizmo_id'] = gizmo_id
        created_at = item['created_at']
        params['created_at'] = created_at
        updated_at = item['updated_at']
        params['updated_at'] = updated_at
        exists_gpts = get_gpts_by_gizmo_id(gizmo_id)
        if exists_gpts and exists_gpts['updated_at'] == updated_at:
            continue
        openai_author_id = get_or_create_author(jdata['gizmo']['author'])
        tools_ids = []
        for item2 in jdata['tools']:
            tool_id = get_or_create_tool(item2)
            tools_ids.append(tool_id)

        # filetype
        filetype_ids = []
        filetype_image_ids = []
        for item2 in jdata['product_features']['attachments']['accepted_mime_types']:
            filetype_id = get_or_create_filetype(item2)
            filetype_ids.append(filetype_id)
        for item2 in jdata['product_features']['attachments']['image_mime_types']:
            filetype_id = get_or_create_filetype(item2)
            filetype_image_ids.append(filetype_id)

        # categories
        category_ids = []
        for item2 in jdata['gizmo']['display']['categories']:
            category_id = get_or_create_category(item2)
            category_ids.append(category_id)

        # file
        file_ids = []
        for item2 in jdata['files']:
            file_id = get_or_create_file(item2)
            file_ids.append(file_id)

        # tags
        tag_ids = []
        for item2 in jdata['gizmo']['tags']:
            tag_id = get_or_create_tag(item2)
            tag_ids.append(tag_id)

        expanded_url = item['expanded_url']
        params['expanded_url'] = expanded_url
        exact_url = item['exact_url']
        params['exact_url'] = exact_url
        last_fetched_info_at = item['last_fetched_info_at']
        params['last_fetched_info_at'] = last_fetched_info_at
        openai_tool_ids = json.dumps(tools_ids)
        params['openai_tool_ids'] = openai_tool_ids
        product_feature_attachment_type = jdata['product_features']['attachments']['type']
        params['product_feature_attachment_type'] = product_feature_attachment_type
        accepted_mime_type_openai_filetype_ids = json.dumps(filetype_ids)
        params['accepted_mime_type_openai_filetype_ids'] = accepted_mime_type_openai_filetype_ids
        image_mime_type_openai_filetype_ids = json.dumps(filetype_image_ids)
        params['image_mime_type_openai_filetype_ids'] = image_mime_type_openai_filetype_ids
        can_accept_all_mime_type = 1 if jdata['product_features']['attachments']['can_accept_all_mime_types']  else 0
        params['can_accept_all_mime_type'] = can_accept_all_mime_type
        openai_file_ids = json.dumps(file_ids)
        params['openai_file_ids'] = openai_file_ids
        gizmo_organization_id = jdata['gizmo']['organization_id']
        params['gizmo_organization_id'] = gizmo_organization_id
        gizmo_short_url = jdata['gizmo']['short_url']
        params['gizmo_short_url'] = gizmo_short_url
        openai_author_id = openai_author_id
        params['openai_author_id'] = openai_author_id
        voice = jdata['gizmo']['voice']['id']
        params['voice'] = voice
        workspace_id = jdata['gizmo']['workspace_id'] if jdata['gizmo']['workspace_id'] else ''
        params['workspace_id'] = workspace_id
        model = jdata['gizmo']['model'] if jdata['gizmo']['model'] else ''
        params['model'] = model
        instructions = jdata['gizmo']['instructions'] if jdata['gizmo']['instructions'] else ''
        params['instructions'] = instructions
        settings = jdata['gizmo']['settings'] if jdata['gizmo']['settings'] else ''
        params['settings'] = settings
        display_name = jdata['gizmo']['display']['name']
        params['display_name'] = display_name
        display_description = jdata['gizmo']['display']['description']
        params['display_description'] = display_description
        prompt_starters = json.dumps(jdata['gizmo']['display']['prompt_starters']) if jdata['gizmo']['display']['prompt_starters'] else ''
        params['prompt_starters'] = prompt_starters
        profile_pic_id = jdata['gizmo']['display']['profile_pic_id'] if 'profile_pic_id' in jdata['gizmo']['display'] and jdata['gizmo']['display']['profile_pic_id'] else ''
        params['profile_pic_id'] = profile_pic_id
        profile_picture_url = jdata['gizmo']['display']['profile_picture_url'] if jdata['gizmo']['display']['profile_picture_url'] else ''
        params['profile_picture_url'] = profile_picture_url
        openai_category_ids = json.dumps(category_ids)
        params['openai_category_ids'] = openai_category_ids
        share_recipient = jdata['gizmo']['share_recipient'] if jdata['gizmo']['share_recipient'] else ''
        params['share_recipient'] = share_recipient
        display_created_at = jdata['gizmo']['created_at'] if 'created_at' in jdata['gizmo'] else ''
        params['display_created_at'] = display_created_at
        display_updated_at = jdata['gizmo']['updated_at'] if 'updated_at' in jdata['gizmo'] else ''
        params['display_updated_at'] = display_updated_at
        last_interacted_at = jdata['gizmo']['last_interacted_at'] if jdata['gizmo']['last_interacted_at'] else ''
        params['last_interacted_at'] = last_interacted_at
        num_interactions = jdata['gizmo']['num_interactions'] if 'num_interactions' in jdata['gizmo'] and jdata['gizmo']['num_interactions'] else ''
        params['num_interactions'] = num_interactions
        openai_tag_ids = json.dumps(tag_ids)
        params['openai_tag_ids'] = openai_tag_ids
        version = jdata['gizmo']['version'] if jdata['gizmo']['version'] else ''
        params['version'] = version
        live_version = jdata['gizmo']['live_version'] if jdata['gizmo']['live_version'] else ''
        params['live_version'] = live_version
        training_disabled = jdata['gizmo']['training_disabled'] if jdata['gizmo']['training_disabled'] else ''
        params['training_disabled'] = training_disabled
        sharing_targets = json.dumps(jdata['gizmo']['sharing_targets']) if 'sharing_targets' in jdata['gizmo'] and jdata['gizmo']['sharing_targets'] else ''
        params['sharing_targets'] = sharing_targets
        appeal_info = json.dumps(jdata['gizmo']['appeal_info']) if jdata['gizmo']['appeal_info'] else ''
        params['appeal_info'] = appeal_info
        vanity_metrics_num_conversations = jdata['gizmo']['vanity_metrics']['num_conversations'] if 'vanity_metrics' in jdata['gizmo'] and jdata['gizmo']['vanity_metrics'] and 'num_conversations' in jdata['gizmo']['vanity_metrics'] and jdata['gizmo']['vanity_metrics']['num_conversations'] else ''
        params['vanity_metrics_num_conversations'] = vanity_metrics_num_conversations
        vanity_metrics_num_conversations_str = jdata['gizmo']['vanity_metrics']['num_conversations_str'] if 'vanity_metrics' in jdata['gizmo'] and jdata['gizmo']['vanity_metrics'] and 'num_conversations_str' in jdata['gizmo']['vanity_metrics'] and jdata['gizmo']['vanity_metrics']['num_conversations_str'] else ''
        params['vanity_metrics_num_conversations_str'] = vanity_metrics_num_conversations_str
        vanity_metrics_num_pins = jdata['gizmo']['vanity_metrics']['num_pins'] if 'vanity_metrics' in jdata['gizmo'] and jdata['gizmo']['vanity_metrics'] and 'num_pins' in jdata['gizmo']['vanity_metrics'] else 0
        params['vanity_metrics_num_pins'] = vanity_metrics_num_pins
        vanity_metrics_created_ago_str = jdata['gizmo']['vanity_metrics']['created_ago_str'] if 'vanity_metrics' in jdata['gizmo'] and jdata['gizmo']['vanity_metrics'] and 'created_ago_str' in jdata['gizmo']['vanity_metrics'] and jdata['gizmo']['vanity_metrics']['created_ago_str'] else ''
        params['vanity_metrics_created_ago_str'] = vanity_metrics_created_ago_str
        vanity_metrics_review_stats_total = jdata['gizmo']['vanity_metrics']['review_stats']['total'] if 'vanity_metrics' in jdata['gizmo'] and jdata['gizmo']['vanity_metrics'] and 'review_stats' in jdata['gizmo']['vanity_metrics'] and jdata['gizmo']['vanity_metrics']['review_stats'] and 'total' in jdata['gizmo']['vanity_metrics']['review_stats'] else 0
        params['vanity_metrics_review_stats_total'] = vanity_metrics_review_stats_total
        vanity_metrics_review_stats_count = jdata['gizmo']['vanity_metrics']['review_stats']['count'] if 'vanity_metrics' in jdata['gizmo'] and jdata['gizmo']['vanity_metrics'] and 'review_stats' in jdata['gizmo']['vanity_metrics'] and jdata['gizmo']['vanity_metrics']['review_stats'] and 'count' in jdata['gizmo']['vanity_metrics']['review_stats'] else 0
        params['vanity_metrics_review_stats_count'] = vanity_metrics_review_stats_count
        workspace_approval_date = jdata['gizmo']['workspace_approval_date'] if 'workspace_approval_date' in jdata['gizmo'] and  jdata['gizmo']['workspace_approval_date'] else ''
        params['workspace_approval_date'] = workspace_approval_date
        workspace_approved = jdata['gizmo']['workspace_approved'] if 'workspace_approved' in jdata['gizmo'] and jdata['gizmo']['workspace_approved'] else ''
        params['workspace_approved'] = workspace_approved
        sharing = json.dumps(jdata['gizmo']['sharing']) if 'sharing' in jdata['gizmo'] and jdata['gizmo']['sharing'] else ''
        params['sharing'] = sharing
        if exists_gpts:
            update_gpts(exists_gpts['id'], params)
        else:
            create_gpts(params)


if __name__ == '__main__':
    main()
