# frozen_string_literal: true

# CB-Remix multilingual helpers
#
# Liquid filters that let CollectionBuilder templates work in more than one
# language, with as few edits to the upstream templates as possible.
#
# Site languages come from `site_languages` in _config.yml. The first one is
# the default language (pages at the site root); every other language lives
# under its own folder, e.g. /es/. A page's language is `page.lang`.
#
#   {{ '/browse.html' | lang_url }}
#       Like `relative_url`, but adds "/es" in front of the path on Spanish
#       pages: /browse.html -> /CollectionBuilder-Remix/es/browse.html
#       Full URLs (https://...) and anchors (#...) are returned unchanged.
#       An optional argument forces a language: {{ '/' | lang_url: 'es' }}
#
#   {{ item | lang_title }}
#       The item's title in the page language: "title-es" on Spanish pages,
#       falling back to "title" when there is no translation.
#
#   {{ 'home-learn' | translate: 'Learn More' }}
#       Text from _data/config-translation.csv for the page language, with a
#       fallback. Same as {% include translate.html id="home-learn" default="Learn More" %}
#
#   {{ 'title' | lang_site }}
#       The site title in the page language (also 'tagline', 'description'),
#       from lang_site_title etc. in site_languages.
#
#   {{ page | is_default_lang }}
#       true on default-language pages.

module CollectionBuilderMultilingual
  module Filters
    def lang_url(input, lang = nil)
      path = input.to_s
      return path if path.empty? || external_or_anchor?(path)

      lang = (lang || cb_page_lang).to_s
      unless lang.empty? || lang == cb_default_lang.to_s || lang == 'none'
        path = "/#{path}" unless path.start_with?('/')
        path = "/#{lang}#{path}" unless path == "/#{lang}" || path.start_with?("/#{lang}/")
      end
      relative_url(path)
    end

    def lang_title(item, lang = nil)
      return item unless item.respond_to?(:[])

      lang = (lang || cb_page_lang).to_s
      if !lang.empty? && lang != cb_default_lang.to_s
        translated = item["title-#{lang}"]
        return translated if translated && !translated.to_s.strip.empty?
      end
      item['title']
    end

    def translate(id, default = nil, lang = nil)
      lang = (lang || cb_page_lang).to_s
      rows = @context.registers[:site].data['config-translation'] || []
      row = rows.find { |r| r['translate_id'].to_s.strip == id.to_s.strip }
      value = row && row[lang]
      value.nil? || value.to_s.strip.empty? ? default : value
    end

    # {{ 'title' | lang_site }} -> site title in the page language
    # (site.title, or lang_site_title from site_languages). Also 'tagline', 'description'.
    def lang_site(field, lang = nil)
      site = @context.registers[:site]
      lang = (lang || cb_page_lang).to_s
      unless lang.empty? || lang == cb_default_lang.to_s
        entry = (site.config['site_languages'] || []).find { |l| l['lang_id'].to_s == lang }
        value = entry && entry["lang_site_#{field}"]
        return value unless value.nil? || value.to_s.strip.empty?
      end
      site.config[field.to_s]
    end

    def is_default_lang(page = nil)
      lang = page.respond_to?(:[]) && page['lang'] ? page['lang'].to_s : cb_page_lang.to_s
      lang.empty? || lang == cb_default_lang.to_s
    end

    private

    def external_or_anchor?(path)
      path.match?(%r{\A[a-z][a-z0-9+.-]*:}i) || path.start_with?('//', '#')
    end

    def cb_default_lang
      langs = @context.registers[:site].config['site_languages']
      langs.is_a?(Array) && langs.first ? langs.first['lang_id'] : nil
    end

    def cb_page_lang
      page = @context.registers[:page]
      lang = page['lang'] if page.respond_to?(:[])
      lang || cb_default_lang
    end
  end
end

Liquid::Template.register_filter(CollectionBuilderMultilingual::Filters)
